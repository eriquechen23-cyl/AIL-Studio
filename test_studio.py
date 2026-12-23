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


    def test_rename_and_description(self):
        from studio import demo,edit,dependencies
        d=demo()
        edit(d,'Truck','貨車','讀取車輛')
        self.assertIn('貨車',dependencies(d)['DispatchOrder'])
        self.assertIn('讀取車輛',brief(json.loads(json.dumps(d))))
        with self.assertRaises(ValueError):edit(d,'貨車','Driver','')

    def test_parallel(self):
        from studio import demo,dependencies,run_parallel
        from threading import Barrier
        barrier=Barrier(2,timeout=5)
        done=[]
        def task(k):
            if k in ('Truck','Driver'):barrier.wait()
            done.append(k)
        run_parallel(dependencies(demo()),task)
        self.assertEqual(done[0],'START')
        self.assertEqual(done[-1],'DispatchOrder')
        self.assertCountEqual(done[1:3],['Truck','Driver'])

    def test_bad_graph(self):
        from studio import demo,link
        d=demo()
        link(d,'DispatchOrder','Truck')
        with self.assertRaises(ValueError):brief(d)
        d=demo()
        d['relations'].pop(0)
        with self.assertRaises(ValueError):brief(d)
