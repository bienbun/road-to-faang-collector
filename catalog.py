import json,sqlite3
from datetime import datetime,timezone
from urllib.parse import parse_qsl,urlencode
import re
from urllib.parse import urlsplit, urljoin
from html.parser import HTMLParser

def requisition(url):
    u = urlsplit(url)
    host, path = u.hostname or '', u.path.rstrip('/')
    if host in ('boards.greenhouse.io','job-boards.greenhouse.io','job-boards.eu.greenhouse.io','boards.eu.greenhouse.io'):
        m = re.fullmatch(r'/([\w-]+)/jobs/(\d+)(?:/apply)?', path)
        if m:
            return 'gh:'+('eu:' if '.eu.' in host else 'us:')+m[1].lower()+':'+m[2]
    if host in ('www.tesla.com','tesla.com'):
        m = re.search(r'/careers/search/job/(?:[\w-]+-)?(\d+)(?:/apply)?$',path)
        if m:
            return 'tesla:'+m[1]
    if host.endswith('.myworkdayjobs.com') and '/job/' in path:
        m = re.search(r'_(R(?:EQ)?[-_]?\d+)(?:/apply)?$',path,re.I)
        if m:
            return host+':'+m[1].upper()
    if host in ('jobs.lever.co','jobs.ashbyhq.com'):
        m = re.fullmatch(r'/([\w-]+)/([a-f0-9-]{36})(?:/apply|/application)?',path,re.I)
        if m:
            return host+':'+m[1]+':'+m[2].lower()

feed='https://raw.githubusercontent.com/SimplifyJobs/Summer2027-Internships/HEAD/.github/scripts/listings.json'
def key(url):
 u=urlsplit(url)
 if u.scheme!='https' or not u.hostname:raise ValueError('Expected HTTPS job link')
 return u.netloc.lower()+u.path.rstrip('/')+'?'+urlencode(sorted((k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in ('fbclid','gclid')))+('#'+u.fragment if u.fragment else '')
def snapshot(rows):
    jobs,refs={},{}
    for x in rows:
        if type(x['active'])!=bool or type(x['is_visible'])!=bool:
            raise ValueError('Unrecognized feed format')
        if not x['active'] or not x['is_visible'] or not x['url'].startswith('https://'):
            continue
        u=x['url']
        if urlsplit(u).username or any(ch.isspace() for ch in u):
            continue
        k=requisition(u) or 'url:'+key(u)
        d=x.get('degrees') or []
        terms=x.get('terms') or []
        track='SWE 2027'
        if terms and not set(terms)&{'Summer 2027','N/A'}:
            track='Other season'
        elif d and set(d)<={"Master's","PhD","MBA","JD","MD"}:
            track='Graduate'
        elif x['category']!='Software':
            track='Other field'
        elif "Bachelor's" not in d or 'Summer 2027' not in terms:
            track='Review'
        date=datetime.fromtimestamp(x['date_posted'],timezone.utc).date().isoformat()
        jobs[k]=(x['company_name'],x['title'],', '.join(x['locations']),u,date,track)
        refs[x['id']]=k
    return jobs,refs
