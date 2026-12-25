import health
import watch
"""Public sources only. Never request URLs supplied in job descriptions."""
import concurrent.futures as futures
from datetime import datetime, timezone, timedelta
from html import unescape
from urllib.parse import urlsplit, parse_qsl
import json, re, subprocess, uuid
from catalog import key, requisition

GH='stripe cloudflare databricks figma roblox discord coinbase lyft dropbox mongodb twilio okta pinterest airbnb duolingo reddit'.split()
ASH='openai ramp linear notion replit perplexity'.split()
STATES=set('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
ROLE=r'\b(software|swe|full[ -]?stack|back[ -]?end|front[ -]?end|platform engineer|developer|site reliability|devops|ios engineer|android engineer|machine learning engineer|infrastructure engineer)\b'
BAD=r'\b(ph\.?d|masters?|graduate only|high school|new grad|fall|winter|spring|2026|2028|mba)\b'
def date(ts):
    return datetime.fromtimestamp(ts,timezone.utc).date().isoformat()
def fetch(url,redirect=False):
    args=['curl','-fsS','--proto','=https','--max-time','22','--max-filesize','40000000']
    if redirect: args+=['-I','-o','/dev/null','-w','%{redirect_url}']
    return subprocess.check_output(args+[url],text=True,timeout=26,stderr=subprocess.PIPE)
def read(url):return json.loads(fetch(url))
def plain(s):return ' '.join(unescape(re.sub('<[^>]*>',' ',s)).split())
def safe(u):
    p=urlsplit(u)
    return p.scheme=='https' and p.hostname and '.' in p.hostname and not p.username and len(u)<=2048 and not re.search(r'[\s<>\\]|(?:token|signature|session)=',u,re.I)
def ident(u):
    if watch.identity(u):return watch.identity(u)
    p=urlsplit(u)
    if p.hostname=='jobs.ashbyhq.com':
        aid=re.fullmatch(r'/[^/]+/([a-fA-F0-9-]{36})(?:/application|/apply)?/?',p.path)
        if aid:return 'ashby:'+aid[1].lower()
    if p.hostname in ('studentcareers-jhuapl.icims.com','careers.jhuapl.edu'):
        match_id=re.match(r'/jobs/([0-9]+)(?:/|$)',p.path)
        if match_id:return 'jhuapl:'+match_id[1]
    if p.hostname.endswith('.myworkdayjobs.com') and '/job/' in p.path:
        code=p.path.rstrip('/').split('_')[-1].split('/')[0]
        if re.fullmatch(r'[a-zA-Z-]*[0-9][a-zA-Z0-9-]*',code):return p.hostname+':'+code.upper()
    gh=dict(parse_qsl(p.query)).get('gh_jid')
    if gh and gh.isdigit():return 'greenhouse:'+gh
    if p.hostname in ['boards.greenhouse.io','job-boards.greenhouse.io']:
        m=re.search('/jobs/(\\d+)',p.path)
        if m:return 'greenhouse:'+m[1]
    return (requisition(u) or 'url:'+key(u)).lower() if p.hostname=='jobs.ashbyhq.com' else requisition(u) or 'url:'+key(u)
def summer(text):
    return bool(re.search(r'\bsummer\s+(?:of\s+)?2027|\b(?:may|june?)\s+\d{1,2}(?:st|nd|rd|th)?,?\s+2027\s*(?:-|–|—|to|through)\s*(?:august|aug|sep|september)\b',text,re.I))

def match(title):
    title=re.sub(r"\b(?:BS|bachelor(?:'s)?)\s*(?:/|or|and|,)\s*(?:MS|master(?:'s)?)\b",'BS',title,flags=re.I)
    if re.search(r'\b(?:MS|MBA)\s+(?:only|intern)|\bMS$',title):return False
    return re.search(ROLE,title,re.I) and re.search(r'\bintern(?:ship)?s?\b',title,re.I) and not re.search(BAD,title,re.I)
def us(loc):
    return bool(re.search(r'\b(?:United States|USA|NYC|San Francisco|New York City|Austin|Seattle|Boston|San Jose|Palo Alto|Mountain View|California|Texas)\b',loc) or
        any(x in STATES for x in re.findall(r',\s*([A-Z]{2})\b(?!,?\s*(?:Australia|Canada))',loc)))
def board(src):
    provider,slug=src.split(':')
    if provider=='gh':
        items=read('https://boards-api.greenhouse.io/v1/boards/'+slug+'/jobs')['jobs']
    else:items=read('https://api.ashbyhq.com/posting-api/job-board/'+slug)['jobs']
    health.count(len(items))
    if not items:raise ValueError('empty board')
    for x in items:
        t=x['title']
        if not match(t) or not x.get('isListed',True):continue
        if provider=='gh':
            u,l,d=x['absolute_url'],x['location']['name'],x.get('first_published')
            if not d:continue
        else:
            u,l,d=x['jobUrl'],x['location'],x['publishedAt']
        if '2027' not in t:
            if provider=='gh':
                if d[:10]<'2026-11-07':continue
                detail=read('https://boards-api.greenhouse.io/v1/boards/'+slug+'/jobs/'+str(int(x['id'])))
                if not summer(plain(unescape(detail.get('content','')))):t+=' (term unverified)'
            elif not summer(x.get('descriptionPlain','')):t+=' (term unverified)'
        if not us(l) and '(USA)' in t:l='United States'
        if not us(l): continue
        yield {'openai':'OpenAI','mongodb':'MongoDB','replit':'Replit'}.get(slug,slug.title()),t,l,u,d[:10]
def vansh(today):
    items=read('https://raw.githubusercontent.com/vanshb03/Summer2027-Internships/HEAD/.github/scripts/listings.json')
    health.count(len(items))
    if len(items)<100:raise ValueError('short feed')
    failed=0
    for x in sorted(items,key=lambda x:x['date_posted'],reverse=True):
        d=date(x['date_posted'])
        if d<'2026-11-07':break
        if d<(today-timedelta(days=14)).isoformat() and x['company_name'] not in watch.COMPANIES:continue
        if x['season']!='Summer' or not x['active'] or not x['is_visible'] or not match(x['title']):continue
        l=', '.join(x['locations'])
        if not us(l):continue
        u=x['url']
        if re.fullmatch('https://go.vansh.nyc/[A-Za-z0-9_-]+',u):
            try:u=fetch(u,True)
            except Exception:u=''
            if not u:
                failed+=1
                if failed>=4:break
                continue
        yield x['company_name'],x['title'],l,u,d
    if failed:raise ValueError('partial redirects')
def extra(today):
    body=fetch('https://raw.githubusercontent.com/yt6363/summer-2027-internships/HEAD/README.md')
    section=body.split('## Software engineering\n')[1].split('\n## ')[0]
    for line in section.splitlines():
        parts=[p.strip() for p in line.strip('|').split('|')]
        if len(parts)!=5 or not parts[0].startswith('['):continue
        health.count()
        c,t,l,age,link=parts
        if not match(t) or not re.fullmatch(r'\d+[hdm]',age):continue
        d=today-timedelta(**{dict(d='days',h='hours',m='minutes')[age[-1]]:int(age[:-1])})
        if link.startswith('[Apply](https://'):yield c[1:].split(']')[0],t,l,link[8:-1],d.isoformat()[:10]
def hacker():
    base='https://hn.algolia.com/api/v1/search_by_date?tags='
    stories=read(base+'story,author_whoishiring&hitsPerPage=10')['hits']
    story=next(x['objectID'] for x in stories if x['title'].startswith('Ask HN: Who is hiring? ('))
    hits=read(base+'comment,story_'+story+'&query=intern&hitsPerPage=500')['hits']
    health.count(len(hits))
    for x in hits:
        if str(x['parent_id'])!=story:continue
        raw=x.get('comment_text') or ''
        text=plain(raw)
        company=text.split('|')[0][:60]
        for para in raw.split('<p>'):
            t=plain(para)
            if not re.search(r'\bintern(?:ship)?s?\b',t,re.I):continue
            if re.search(r'\b(?:no|not (?:hiring|accepting)) (?:summer )?intern',t,re.I):continue
            if re.search(r'\b(?:prior experience|proof of work|past internships|previous internships|internships, open source)\b',t,re.I):continue
            if not match(t) and not (re.search(ROLE,text[:220],re.I) and not re.search(BAD,t,re.I)):continue
            if not us(text) and not re.search(r'\bUS\b',text):continue
            links=[unescape(u) for u in re.findall('href="(https://[^"]+)"',para)]
            specific=next((u for u in links if requisition(u) or watch.identity(u)),None)
            url=specific or 'https://news.ycombinator.com/item?id='+str(int(x['objectID']))
            title=t[:110]
            if not specific or not summer(t):title+=' (term unverified)'
            yield company,title,'United States',url,x['created_at'][:10]
            break
def direct():
    base='https://directconsideration.com'
    issues=list(dict.fromkeys(re.findall(r'href="(?:https://directconsideration.com)?(/p/direct-consideration-\d+)"',fetch(base))))
    if not issues:raise ValueError('missing issues')
    for path in issues[:4]:
        raw=fetch(base+path)
        day=re.search(r'(?:datePublished"\s*:\s*"|datetime=")(\d{4}-\d\d-\d\d)',raw)
        if not day:raise ValueError('missing issue date')
        health.count()
        for section in re.split(r'<h[1-4]\b[^>]*>',raw)[1:]:
            title=plain(section.split('</h')[0])
            if not match(title) or '2027' not in plain(section) or not us(plain(section)):continue
            for u,c in re.findall(r'<a [^>]*href="(https://[^"]+)"[^>]*>(.*?)</a>',section,re.S):
                if plain(c).startswith('Apply to '):
                    yield plain(c)[9:].strip(' →'),title,'United States',unescape(u),day[1]
def collect():
    today=datetime.now(timezone.utc).date()
    funcs={'Vansh':lambda:vansh(today),'YT6363':lambda:extra(today),'HN':hacker,'Direct':direct}
    for name in ('apple','google','amazon','faang','speedy','apply'):
        funcs['watch:'+name]=lambda name=name:watch.candidates(name,today)
    for src in ['gh:'+x for x in GH]+['ash:'+x for x in ASH]:
        funcs[src]=lambda src=src:board(src)
    def run(src):
        health.start(src)
        rows=[]
        try:
            for c,t,l,u,d in funcs[src]():
                if not safe(u) or not '2026-11-07'<=d<=today.isoformat() or not us(l):continue
                if not re.search(r'(?:United States|USA)',l) and not any(x in STATES for x in re.findall(r',\s*([A-Z]{2})(?=,|$)',l)):l+=', United States'
                rows.append((c,t,l,u,d,'Review' if '(term unverified)' in t else 'SWE 2027'))
            if not health.local.row['raw'] and src not in ('HN','watch:amazon'):raise ValueError('empty parser')
            health.finish(rows)
            print(src,'candidates',len(rows))
            return rows,True
        except Exception as e:
            reason='HTTP error' if isinstance(e,subprocess.CalledProcessError) else type(e).__name__
            if isinstance(e,subprocess.CalledProcessError) and e.stderr:
                status=re.search(r'error: (\d{3})',str(e.stderr))
                if status:reason='HTTP '+status[1]
            if str(e) in ('page limit','repeated page','partial redirects'):reason=str(e)
            health.finish(rows,reason)
            print(src,'incomplete',type(e).__name__)
            return rows,False
    with futures.ThreadPoolExecutor(6) as pool:return dict(zip(funcs,pool.map(run,funcs)))

def merge(primary,old,feeds):
    known={ident(x['url']) for x in primary if x.get('url','').startswith('https://')}
    workable={(x['company_name'].lower(),x['title'].lower(),', '.join(x['locations']).lower(),date(x['date_posted'])) for x in primary if x.get('url','').startswith('https://apply.workable.com/')}
    prior={ident(r[4]):k for k,r in old.items()}
    signatures=[watch.nv_signature((x['company_name'],x['title'],', '.join(x['locations']),x['url'],date(x['date_posted']))) for x in primary if x.get('company_name')=='NVIDIA']
    previous={k:watch.nv_signature(v[1:]) for k,v in old.items() if v[1]=='NVIDIA'}
    current={ident(row[3]) for rows,_ in feeds.values() for row in rows if row[0]=='NVIDIA'}
    out={}
    for src,(rows,ok) in sorted(feeds.items(),key=lambda x:0 if ':' in x[0] and not x[0].startswith('watch:') else 1):
        for row in rows:
            u=row[3]
            token=ident(u)
            if token in known or watch.overlap(row,signatures):continue
            if token not in prior and watch.overlap(row,previous.values()):
                matches=[k for k,v in previous.items() if watch.overlap(row,[v])]
                if any(ident(old[k][4]) in current for k in matches):continue
                if len(matches)==1 and matches[0] not in out:prior[token]=matches[0]
            if u.startswith('https://jobs.workable.com/view/') and tuple(x.lower() for x in (*row[:3],row[4])) in workable:continue
            signatures.append(watch.nv_signature(row))
            known.add(token)
            k=prior.get(token) or watch.identity(u) or requisition(u) or 'url:'+key(u)
            d=old[k][5] if k in old else row[4]
            out[k]=(str(uuid.uuid5(uuid.NAMESPACE_URL,k)),*row[:4],d,row[5],src)
    for k,r in old.items():
        if k not in out and not feeds.get(r[-1],([],False))[1] and ident(r[4]) not in known:
            out[k]=r
    return out
