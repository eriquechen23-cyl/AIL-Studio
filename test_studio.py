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
        doc['entities']['準備餐點']=[400,80,'','']
        doc['relations'].append(['START','read','準備餐點'])
        self.assertIn('START → read → 準備餐點',brief(json.loads(json.dumps(doc))))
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
        edit(d,'準備餐點','打包水果','挑選蘋果')
        self.assertIn('打包水果',dependencies(d)['整理清單'])
        self.assertIn('挑選蘋果',brief(json.loads(json.dumps(d))))
        with self.assertRaises(ValueError):edit(d,'打包水果','準備用品','')

    def test_parallel(self):
        from studio import demo,dependencies,run_parallel
        from threading import Barrier
        barrier=Barrier(2,timeout=5)
        done=[]
        def task(k):
            if k in ('準備餐點','準備用品'):barrier.wait()
            done.append(k)
        run_parallel(dependencies(demo()),task)
        self.assertEqual(done[0],'START')
        self.assertEqual(done[-1],'整理清單')
        self.assertCountEqual(done[1:3],['準備餐點','準備用品'])

    def test_bad_graph(self):
        from studio import demo,link
        d=demo()
        link(d,'整理清單','準備餐點')
        with self.assertRaises(ValueError):brief(d)
        d=demo()
        d['relations'].pop(0)
        with self.assertRaises(ValueError):brief(d)

    def test_examples(self):
        from studio import reading,demo,description,dependencies
        for make in [reading,demo]:
            d=validate(json.loads(json.dumps(make())))
            self.assertIn(d['summary'],brief(d))
            self.assertTrue(all(description(d,k) for k in d['entities'] if k!='START'))
            self.assertEqual(len(dependencies(d)),len(d['entities']))
        self.assertEqual(dependencies(reading())['寫下感想'],['摘錄句子'])
