"""US internship watchlist. Accept links only on known employer domains."""
import re
from urllib.parse import urlsplit
from datetime import datetime, timedelta
from html import unescape

COMPANIES='Apple Google Amazon Meta Microsoft NVIDIA AMD Tesla'.split()
PATTERNS=[
 ('jobs.apple.com',r'/details/(\d+)'),
 ('google.com',r'/jobs/results/(\d+)'),
 ('amazon.jobs',r'/jobs/(\d+)'),
 ('metacareers.com',r'/jobs/(\d+)'),
 ('apply.careers.microsoft.com',r'/careers/job/(\d+)'),
 ('nvidia.wd5.myworkdayjobs.com',r'_(JR\d+)'),
 ('careers.amd.com',r'/jobs/(\d+)'),
 ('tesla.com',r'/careers/search/job/(?:[\w-]+-)?(\d+)')]
def identity(url):
    p=urlsplit(url)
    if p.hostname=='nvidia.eightfold.ai':
        code=re.fullmatch(r'/careers/job/(\d+)/?',p.path)
        if code:return 'watch:nvidia:ef'+code[1]
    for name,(domain,pattern) in zip(COMPANIES,PATTERNS):
        if p.hostname not in (domain,'www.'+domain):continue
        m=re.search(pattern+r'(?=[-/]|$)',p.path,re.I)
        if m:return 'watch:'+name.lower()+':'+m[1].upper()

RAW='https://raw.githubusercontent.com/'
FAANG=RAW+'Emjumaev/FAANG-2027-Internships-Tracker/main/README.md'
SPEED=RAW+'speedyapply/2027-SWE-College-Jobs/HEAD/README.md'
APPLY=RAW+'ApplyGuy/2027-Internships/main/data/internships.json'
APPLE='https://jobs.apple.com/en-us/search?team=internships-STDNT-INTRN&location=united-states-USA'
GOOGLE='https://www.google.com/about/careers/applications/jobs/results/?q=software%20intern&location=United%20States'
AMAZON='https://www.amazon.jobs/en/search.json?base_query=software%20intern&country=USA&result_limit=100'

def feed(src,today):
    from boards import fetch,read,plain
    if src=='faang':
        body=fetch(FAANG)
        if '## Amazon' not in body:raise ValueError('missing company tables')
        for line in body.splitlines():
            m=re.match(r'^\| \[(.+?)\]\((https://[^)]+)\)[^|]*\|[^|]*\|([^|]*)\|([^|]*)\|\s*(\d{4}-\d\d-\d\d)',line)
            if not m:continue
            title,url,degree,loc,day=m.groups()
            if re.search(r'PhD|Master|\bMS\b',degree,re.I) and not re.search('BS|Bachelor',degree,re.I):continue
            loc=re.sub(r'^US, ','United States, ',loc.strip())
            yield title,url,loc,day
    elif src=='speedy':
        body=fetch(SPEED).split('## 2027 USA SWE Internships')[1]
        for line in body.splitlines():
            cells=[p.strip() for p in line.strip('|').split('|')]
            if len(cells)!=6:continue
            _,title,loc,_,link,age=cells
            m=re.search(r'href="(https://[^"]+)"',link)
            if m and re.fullmatch(r'\d+d',age):
                yield plain(title),unescape(m[1]),plain(loc),(today-timedelta(days=int(age[:-1]))).isoformat()
    elif src=='apply':
        for x in read(APPLY)['jobs']:
            if x.get('listingUrl'):yield x['title'],x['listingUrl'],x['location'],x['posted']
    elif src=='apple':
        body=fetch(APPLE).replace('\\"','"')
        hits=re.findall(r'"positionId":"(\d+)","postingDate":"[^"]+","postingTitle":"([^"]+)".{0,250}?"postDateInGMT":"([\d-]{10})',body)
        if not hits:raise ValueError('missing Apple results')
        for code,title,day in hits:
            yield title,'https://jobs.apple.com/en-us/details/'+code,'United States',day
    elif src=='google':
        body=fetch(GOOGLE)
        hits=re.findall(r'href="jobs/results/(\d+)-([\w-]+)',body)
        if not hits:raise ValueError('missing Google results')
        for code,slug in hits:
            yield slug.replace('-',' ').title(),'https://www.google.com/about/careers/applications/jobs/results/'+code,'United States',today.isoformat()
    elif src=='amazon':
        for x in read(AMAZON)['jobs']:
            if x['country_code']!='USA' or 'twitch' in x['description'].lower():continue
            yield x['title'],'https://www.amazon.jobs'+x['job_path'],x['location']+', United States',datetime.strptime(x['posted_date'],'%B %d, %Y').date().isoformat()

def candidates(src,today):
    from boards import match
    for t,u,l,d in feed(src,today):
        token=identity(u)
        if not token or not match(t) or re.search(r'developer relationship management',t,re.I):continue
        if src in ('apple','google','amazon','faang') and not re.search(r'2027|\b27\b',t):continue
        name=next(c for c in COMPANIES if c.lower()==token.split(':')[1])
        yield name,t,l,u,d

def nv_signature(row):
    # Separate NVIDIA systems sometimes publish one internship with unrelated IDs.
    company,title,loc,url,day=row[:5]
    if not (identity(url) or '').startswith('watch:nvidia:'):return None
    title=re.sub(r'\b(?:summer\s*)?2027\b','',title.lower())
    norm=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
    return norm(title),norm(loc),urlsplit(url).hostname,datetime.fromisoformat(day)

def overlap(row,signatures):
    a=nv_signature(row)
    if not a:return False
    return any(b and a[:2]==b[:2] and a[2]!=b[2] and abs((a[3]-b[3]).days)<=3 for b in signatures)
