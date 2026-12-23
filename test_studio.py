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
