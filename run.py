"""Read public job listings and send only changed records to the catalog."""
import json
import os
import base64
import time
from urllib.error import HTTPError
import urllib.request as http
from catalog import feed, snapshot
from boards import collect, merge
from reconcile import reconcile,summary
from watch import identity

def canonical(rows, previous):
    jobs,refs=snapshot(rows)
    existing={identity(v[4]):k for k,v in previous.items() if identity(v[4])}
    def stable(k):
        token=identity(jobs[k][3])
        return existing.get(token,token) if token else k
    return {stable(k):v for k,v in jobs.items()},{r:stable(k) for r,k in refs.items()}

def delta(rows, old, extras=None):
    jobs, refs = canonical(rows,{**(extras or {}),**old})
    reverse = {k: ref for ref, k in refs.items()}
    if not old or len(jobs) < len(old)*0.7 or len(old.keys()-jobs.keys()) > len(old)*0.3:
        raise ValueError("Unexpected feed change. Retaining prior catalog.")
    changes = [[k, None, None] for k in old.keys()-jobs.keys()]
    for k, row in jobs.items():
        if old.get(k) != (reverse[k], *row):
            changes.append([k, reverse[k], row])
    return changes

def main():
    with http.urlopen(feed, timeout=35) as response:
        rows = json.load(response)
    feeds = collect()
    checks=reconcile(rows,feeds)
    endpoint = os.environ['SYNC_URL']
    if not endpoint.startswith('https://') or not endpoint.endswith('.workers.dev/sync'):
        raise ValueError('Set the SYNC_URL repository variable.')
    req = http.Request(os.environ['ACTIONS_ID_TOKEN_REQUEST_URL']+('&' if '?' in os.environ['ACTIONS_ID_TOKEN_REQUEST_URL'] else '?')+'audience=road-to-faang-sync',
                       headers={'Authorization':'Bearer '+os.environ['ACTIONS_ID_TOKEN_REQUEST_TOKEN']})
    with http.urlopen(req, timeout=20) as response:
        token = json.load(response)['value']
    claims=json.loads(base64.urlsafe_b64decode(token.split('.')[1]+'==='))
    for field,value in [('aud','road-to-faang-sync'),('repository',os.environ['GITHUB_REPOSITORY']),
                        ('workflow_ref',os.environ['GITHUB_WORKFLOW_REF']),('ref','refs/heads/main'),
                        ('iss','https://token.actions.githubusercontent.com')]:
        if claims.get(field)!=value:
            raise ValueError('Unexpected Actions claim '+field)
    if not claims.get('nbf',0)<=time.time()<claims['exp']:
        raise ValueError('Runner clock outside identity validity window')
    def call(**payload):
        request = http.Request(endpoint, json.dumps(payload).encode(), headers={
            'Authorization':'Bearer '+token, 'Content-Type':'application/json',
            'User-Agent':'InternshipCollector/1.0'})
        try:
            with http.urlopen(request, timeout=25) as response:
                return json.load(response)
        except HTTPError as err:
            print('Receiver status', err.code, err.headers.get('X-Sync-Step','network'))
            raise
    old, extras, after = {}, {}, ''
    reads = writes = 0
    while True:
        result = call(after=after, meter=True)
        if not after:
            watermark = result['watermark']
        reads += result['reads']
        page = result['results']
        for r in page:
            origin=r.get('origin','simplify')
            target=old if origin=='simplify' else extras
            target[r['job_key']] = tuple(r[f] for f in ('reference','company','title','locations','url','posted','track')) + (() if origin=='simplify' else (origin,))
        if len(page)<200:
            break
        after = page[-1]['job_key']
    changes = delta(rows, old, extras)
    combined=merge(rows,extras,feeds)
    changed=[[k,v[0],v[1:7],v[-1]] for k,v in combined.items() if extras.get(k)!=v]
    primary_keys=set(canonical(rows,{**extras,**old})[0])
    removed=[[k,None,None,extras[k][-1]] for k in extras.keys()-combined.keys() if k not in primary_keys]
    from watch import COMPANIES
    keys={identity(x['url']) for x in rows if x['active'] and x['is_visible'] and x.get('url','').startswith('https://')}
    keys.update(identity(v[4]) for v in combined.values())
    for company in COMPANIES:
        print(company,'active employer IDs across all tracks',sum(1 for k in keys if k and k.startswith('watch:'+company.lower()+':')))
    print('Additional unique roles:',len(combined),'changed:',len(changed),'closed:',len(removed))
    changed.sort(key=lambda x:x[2][4],reverse=True)
    if not extras:
        for change in changed[5:]:change.append(True)
    changes+=changed+removed
    print(len(old),'active records before refresh,',len(changes),'changes')
    for i in range(0,len(changes),10):
        result = call(changes=changes[i:i+10])
        reads += result['reads']
        writes += result['writes']
        if not result.get('ok'):
            raise RuntimeError('Refresh incomplete')
    report=summary(len(primary_keys),feeds,combined,checks)
    report['request']=os.environ.get('REQUEST_ID','')
    report['run']=os.environ.get('GITHUB_RUN_ID','')
    report.update(watermark=watermark, reads=reads, writes=writes,
                  trigger=os.environ.get('GITHUB_EVENT_NAME','manual'),
                  primary_raw=len(rows), primary_matches=len(canonical(rows,{})[1]))
    print('Catalog reads',reads,'writes',writes)
    result=call(report=report)
    print('Refresh complete, command registered',result.get('registered'))

if __name__=='__main__':
    main()
