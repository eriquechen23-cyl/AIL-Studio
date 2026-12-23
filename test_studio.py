import json, unittest
from studio import validate,brief
class Tests(unittest.TestCase):
    def setUp(self):
        self.doc=dict(version=1,entities={'A':[0,0,'x: Int','x > 0'],'B':[300,0,'','']},relations=[['A','包含','B']])
    def test_export(self):
        self.assertIn('A → 包含 → B',brief(self.doc))
        self.assertIn('x > 0',brief(self.doc))
    def test_file(self):
        self.assertEqual(validate(json.loads(json.dumps(self.doc))),self.doc)
    def test_missing_target(self):
        del self.doc['entities']['B']
        with self.assertRaises(ValueError):validate(self.doc)

    def test_project(self):
        from studio import project
        doc=project(' 派車 ')
        self.assertEqual(list(doc['entities']),['START'])
        doc['entities']['Truck']=[400,80,'','']
        doc['relations'].append(['START','read','Truck'])
        self.assertIn('START → read → Truck',brief(json.loads(json.dumps(doc))))
        self.assertEqual(doc['project'],'派車')
        doc['relations'][0].reverse()
        with self.assertRaises(ValueError):validate(doc)
        doc['relations'].clear()
        del doc['entities']['START']
        with self.assertRaises(ValueError):validate(doc)
        with self.assertRaises(ValueError):project(' ')


    def test_notes_and_edges(self):
        from studio import demo,link,drop_node
        d=demo()
        self.assertIsNone(link(d,'Truck','START'))
        self.assertIsNone(link(d,'Truck','Truck'))
        self.assertEqual(link(d,'Truck','PostgreSQL'),3)
        self.assertIn('只列出可派遣的車輛。',brief(validate(json.loads(json.dumps(d)))))
        drop_node(d,'Truck')
        validate(d)
        self.assertNotIn('Truck',d['notes'])
        self.assertEqual(len(d['relations']),1)
