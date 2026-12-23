"""Read public job listings and send only changed records to the catalog."""
import json
import os
import base64
import time
from urllib.error import HTTPError
import urllib.request as http
from catalog import feed, snapshot

def delta(rows, old):
    jobs, refs = snapshot(rows)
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
    old, after = {}, ''
    while True:
        page = call(after=after)
        for r in page:
            old[r['job_key']] = tuple(r[f] for f in ('reference','company','title','locations','url','posted','track'))
        if len(page)<200:
            break
        after = page[-1]['job_key']
    changes = delta(rows, old)
    print(len(old),'active records before refresh,',len(changes),'changes')
    for i in range(0,len(changes),10):
        if not call(changes=changes[i:i+10]).get('ok'):
            raise RuntimeError('Refresh incomplete')
    print('Refresh complete')

if __name__=='__main__':
    main()
