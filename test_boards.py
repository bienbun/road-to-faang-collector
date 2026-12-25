import unittest
from unittest.mock import patch
import boards as b

class Boards(unittest.TestCase):
    def test_merge(self):
        row=('Demo','Software Intern','Austin, TX','https://boards.greenhouse.io/demo/jobs/123','2026-12-20','SWE 2027')
        feeds={'Vansh':([row],True),'gh:demo':([row],True)}
        got=b.merge([],{},feeds)
        self.assertEqual(len(got),1)
        self.assertEqual(next(iter(got.values()))[-1],'gh:demo')
        self.assertEqual(b.merge([],got,{'gh:demo':([],False)}),got)
        self.assertFalse(b.merge([],got,{'gh:demo':([],True)}))
        self.assertFalse(b.merge([{'url':'https://example.org/?gh_jid=123'}],{},feeds))
    def test_filter(self):
        self.assertTrue(b.match('Software Engineering Intern'))
        self.assertFalse(b.match('PhD Software Engineer Intern'))
        self.assertFalse(b.us('Toronto, ON, Canada'))
        self.assertFalse(b.us('Remote'))
        self.assertFalse(b.safe('https://user@host.com/path'))
    def test_newsletter(self):
        with patch.object(b,'fetch',side_effect=['<a href="/p/direct-consideration-055">','<time datetime="2026-12-21"><h3>Demo Summer 2027 SWE Internship</h3>Austin, TX<a href="https://example.org/jobs/1">Apply to Demo →</a>']):
            self.assertEqual(list(b.direct())[0][0],'Demo')
    def test_hn(self):
        with patch.object(b,'read',side_effect=[{'hits':[dict(title='Ask HN: Who is hiring? (December)',objectID='1')]},{'hits':[dict(parent_id=1,comment_text='Demo | Software intern | Austin, TX | Summer 2027 <a href="https://boards.greenhouse.io/demo/jobs/123">Apply</a>',created_at='2026-12-20')]}]):
            self.assertEqual(len(list(b.hacker())),1)

class EmployerAliases(unittest.TestCase):
    def test_apl(self):
        a='https://studentcareers-jhuapl.icims.com/jobs/59843/job?in_iframe=1'
        self.assertEqual(b.ident(a),b.ident('https://careers.jhuapl.edu/jobs/59843?lang=en-us'))
        self.assertNotEqual(b.ident(a),b.ident('https://careers.jhuapl.edu/jobs/59844'))

    def test_ashby(self):
        u='https://jobs.ashbyhq.com/company.com/210a7893-d9e1-4f75-9efb-cbe7879ed018'
        self.assertEqual(b.ident(u),b.ident(u+'/application?embed=true'))

class WatchTests(unittest.TestCase):
    def test_employers(self):
        from watch import identity,COMPANIES
        urls=['jobs.apple.com/en-us/details/200123-001/example','www.google.com/about/careers/applications/jobs/results/123-example','www.amazon.jobs/en/jobs/123/example','www.metacareers.com/jobs/123','apply.careers.microsoft.com/careers/job/123','nvidia.wd5.myworkdayjobs.com/en-US/jobs/job/US/example_JR123','careers.amd.com/jobs/123','www.tesla.com/careers/search/job/software-123']
        for c,u in zip(COMPANIES,urls):
            token=identity('https://'+u)
            self.assertTrue(token.startswith('watch:'+c.lower()+':'))
            self.assertEqual(token,identity('https://'+u+'?utm_source=repo'))
            self.assertNotEqual(token,identity('https://'+u.replace('123','124')))
        self.assertIsNone(identity('https://fakeamazon.jobs/jobs/123'))
    def test_promotion(self):
        from run import canonical
        row=('Amazon','Software Intern','Austin, TX','https://amazon.jobs/jobs/123/apply','2026-12-20','SWE 2027')
        extra=b.merge([],{},{'Vansh':([row],True),'watch:speedy':([row],True)})
        primary=[dict(id='123',company_name='Amazon',url='https://www.amazon.jobs/en/jobs/123/software',active=True,is_visible=True,title=row[1],locations=[row[2]],date_posted=1798000000,category='Software')]
        self.assertEqual(list(extra),list(canonical(primary,extra)[0]))
        self.assertFalse(b.merge(primary,extra,dict(Vansh=([row],True))))
    def test_cross_platform(self):
        ef=('NVIDIA','Developer Relations Intern, Physical AI','Santa Clara, CA','https://nvidia.eightfold.ai/careers/job/893399263418','2026-12-15','SWE 2027')
        wd=('NVIDIA','Developer Relations Intern - Physical AI - Summer 2027','Santa Clara, CA','https://nvidia.wd5.myworkdayjobs.com/jobs/physical_JR2031603','2026-12-16','SWE 2027')
        feeds={'watch:speedy':([wd],True),'Vansh':([ef],True)}
        self.assertEqual(len(b.merge([],{},feeds)),1)
        other=(*wd[:3],wd[3]+'2',*wd[4:])
        self.assertEqual(len(b.merge([],{},dict(Vansh=([wd,other],True)))),2)
        old=b.merge([],{},dict(Vansh=([ef],True)))
        self.assertEqual(list(old),list(b.merge([],old,feeds)))
        self.assertEqual(list(old),list(b.merge([],old,{'watch:speedy':([wd],True)})))
