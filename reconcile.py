"""Compare supplemental leads with the complete primary feed on the runner."""
import concurrent.futures as pool
import json,re,subprocess
from datetime import datetime,timezone
from urllib.parse import urlsplit
import boards as b
from catalog import snapshot
from health import stats

def verify(url):
    p=urlsplit(url)
    # Only use vendor endpoints assembled from validated employer and posting IDs.
    host=re.fullmatch(r'([\w-]+)\.wd\d+\.myworkdayjobs\.com',p.hostname or '',re.ASCII)
    path=re.fullmatch(r'/(?:[a-zA-Z]{2}-[a-zA-Z]{2}/)?([\w-]+)(/job/[\w%/.,()+~-]+)',p.path)
    if not (host and path):return 'unknown'
    endpoint=f'https://{host[0]}/wday/cxs/{host[1]}/{path[1]}{path[2]}'
    try:
        data=subprocess.check_output(['curl','-sS','--max-time','7','--max-filesize','2000000','-w','\n%{http_code}',endpoint],timeout=9,text=True,stderr=subprocess.DEVNULL)
        body,status=data.rsplit('\n',1)
        if status=='410':return 'closed'
        if status!='200':return 'unknown'
        job=json.loads(body)['jobPostingInfo']
        if job.get('endDate') and job['endDate'][:10]<datetime.now(timezone.utc).date().isoformat():return 'closed'
        code=job.get('jobReqId','')
        if code and code.lower() in p.path.lower() and job.get('title') and job.get('jobDescription') and job.get('canApply') is not False:return 'open'
    except (KeyError,ValueError,TypeError,subprocess.SubprocessError):pass
    return 'unknown'

def reconcile(primary,feeds):
    active={b.ident(v[3]):v for v in snapshot(primary)[0].values()}
    history={b.ident(x['url']) for x in primary if x.get('url','').startswith('https://')}
    conflicts={}
    for rows,_ in feeds.values():
        for row in rows:
            token=b.ident(row[3])
            if token in active:
                if active[token][-1]!='SWE 2027':conflicts[token]=(row,'review')
            elif token in history:conflicts[token]=(row,'unknown')
    todo=[]
    hosts=set()
    for key,(row,status) in conflicts.items():
        host=urlsplit(row[3]).hostname
        if status=='unknown' and host not in hosts and len(todo)<40:
            todo.append(key)
            hosts.add(host)
    with pool.ThreadPoolExecutor(4) as workers:
        for k,status in zip(todo,workers.map(verify,[conflicts[k][0][3] for k in todo])):
            conflicts[k]=(conflicts[k][0],status)
    counts=dict(open=0,closed=0,unknown=0,review=0)
    leads=[]
    for row,status in conflicts.values():
        counts[status]+=1
        if status!='closed':leads.append([status,row[0][:60],row[1][:100],row[3]])
    for rows,_ in feeds.values():
        for row in rows:
            token=b.ident(row[3])
            if row[5]=='Review' and token not in history:
                leads.append(['term',row[0][:60],row[1][:100],row[3]])
    leads.sort(key=lambda r:['open','term','unknown','review'].index(r[0]))
    return counts,leads[:100]

def summary(base,feeds,combined,checks):
    report={'base':base}
    if feeds:
        counts,leads=checks
        for name,(rows,_) in feeds.items():
            urls={b.ident(r[3]) for r in rows}
            stats[name]['kept']=sum(1 for v in combined.values() if v[-1]==name and b.ident(v[4]) in urls)
        report.update(sources=stats,conflicts=counts,leads=leads)
    return report
