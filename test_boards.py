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
