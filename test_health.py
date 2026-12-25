import unittest,datetime,json
from unittest.mock import patch
import boards as b,watch,reconcile
class Tests(unittest.TestCase):
 def test_classification(self):
    self.assertTrue(b.summer('May 17, 2027 - August 6, 2027'))
    self.assertFalse(b.summer('Graduation in June 2027'))
    self.assertTrue(b.match("Software Engineer Intern BS/MS"))
    self.assertFalse(b.match("Software Engineer Intern MS only"))
 def test_pages(self):
    with patch.object(b,'fetch',side_effect=['href="jobs/results/1-software-intern" Go to next page','href="jobs/results/2-software-intern"']) as fetch:
        self.assertEqual(len(list(watch.feed('google',datetime.date.today()))),2)
        self.assertIn('page=2',fetch.call_args.args[0])
    item=dict(job_path='/jobs/321',country_code='USA',description='',title='Software Intern',location='US',posted_date='December 15, 2026')
    with patch.object(b,'read',side_effect=[dict(jobs=[item],hits=2),dict(jobs=[dict(item,job_path='/jobs/322')],hits=2)]) as read:
        self.assertEqual(len(list(watch.feed('amazon',datetime.date.today()))),2)
        self.assertIn('offset=1',read.call_args.args[0])
 def test_hn(self):
    hit=dict(parent_id=1,objectID='9',comment_text='Demo | Software Engineer Intern | Austin, TX',created_at='2026-12-20')
    with patch.object(b,'read',side_effect=[{'hits':[dict(title='Ask HN: Who is hiring? (Dec)',objectID='1')]},{'hits':[hit]}]):
        self.assertIn('term unverified',list(b.hacker())[0][1])
 def test_conflicts(self):
    url='https://demo.wd1.myworkdayjobs.com/site/job/US/Software_R123'
    with patch('subprocess.check_output',return_value=json.dumps(dict(jobPostingInfo=dict(title='Intern',jobReqId='R123',jobDescription='open')))+'\n200'):
        self.assertEqual(reconcile.verify(url),'open')
        self.assertEqual(reconcile.verify('https://example.org/'),'unknown')
    with patch('subprocess.check_output',return_value='\n429'):
        self.assertEqual(reconcile.verify(url),'unknown')
