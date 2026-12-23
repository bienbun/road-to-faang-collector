import unittest
from catalog import snapshot
from run import delta

class CatalogTests(unittest.TestCase):
    def test_repeat_and_degree(self):
        row=dict(id='a',active=True,is_visible=True,category='Software',terms=['Summer 2027'],
                 degrees=["Bachelor's","Master's"],company_name='Example',title='Intern',
                 locations=['Austin, TX'],url='https://example.org/job/1',date_posted=1800000000)
        jobs,refs=snapshot([row,dict(row,id='b',url=row['url']+'?utm_source=test')])
        self.assertEqual(len(jobs),1)
        key=refs['a']
        self.assertEqual(jobs[key][-1],'SWE 2027')
        old={key:('a',*snapshot([row])[0][key])}
        self.assertEqual(delta([row],old),[])
        self.assertEqual(delta([dict(row,degrees=["Master's"])],old)[0][2][-1],'Graduate')
        with self.assertRaises(ValueError):
            delta([],old)
