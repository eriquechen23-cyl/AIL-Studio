import json, unittest
from studio import validate,brief
class DirectoryTests(unittest.TestCase):
    def test_folder_move(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from studio import demo, export_pages, edit, drop_node, unpack_md, full_md, folder
        with TemporaryDirectory() as tmp:
            project_path=Path(tmp)/'move.ail'
            base=folder(project_path)
            d=demo()
            k=list(d['entities'])[1]
            old=base/export_pages(d,base)[0][k]
            with old.open('a',encoding='utf8') as f:f.write('手寫補充')
            d.update(folders=['A','A/B'],node_dirs={k:'A/B'})
            edit(d,k,'renamed','new')
            self.assertIn('手寫補充',full_md(d,project_path))
            new=base/export_pages(d,base)[0]['renamed']
            self.assertFalse(old.exists())
            self.assertEqual(new.parent,base/'A/B')
            raw,notes=unpack_md(new)
            self.assertIn('../../INDEX.md',raw)
            self.assertEqual(notes,'手寫補充')
            self.assertEqual(export_pages(d,base)[1],0)
            drop_node(d,'renamed')
            self.assertEqual(validate(d)['node_dirs'],{})

    def test_bad_directories(self):
        from studio import project
        for folders in [['../x'],['..'],['C:'],['NUL.txt'],['a','A'],['/a'],['a/b'],['a.']]:
            with self.assertRaises(ValueError):validate(dict(project('test'),folders=folders))

    def test_directory(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from studio import directory_project, dependencies
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            with self.assertRaises(ValueError):directory_project(root)
            for name in ['a/x.py','b/x.py','a/y.PY','README','.git/config']:
                p=root/name
                p.parent.mkdir(exist_ok=True)
                p.touch()
            for mode,count in [(False,3),(True,2)]:
                d=directory_project(root,mode)
                self.assertEqual(len(dependencies(d)),count+1)
                for name in ['a/x.py','b/x.py','a/y.PY','README']:
                    self.assertIn(name,brief(d))
                self.assertNotIn('.git/config',brief(d))
            for i in range(65):(root/f'x.{i}').touch()
            self.assertIn('x.64',brief(directory_project(root,True)))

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

    def test_search_through_folder_descriptions_and_node_text(self):
        from studio import project_search_records, search_project
        doc=dict(self.doc,folders=['Backend'],node_dirs={'B':'Backend'},
                 folder_descriptions={'Backend':'Module reference'},project='Demo')
        doc['entities']['B'][2]='Fetch API'
        records=project_search_records(doc)
        self.assertEqual(search_project(records,'BACKEND api')[0][:2],('node','B'))
        self.assertEqual(search_project(records,'module reference')[0][:2],('folder','Backend'))
        self.assertEqual(search_project(records,'unmatched'),[])

    def test_html_export_contains_safe_hierarchy_and_connections(self):
        from studio import export_architecture
        title='</script><script>example()</script>'
        doc=dict(self.doc,project=title,folders=['Docs'],node_dirs={'B':'Docs'},
                 folder_descriptions={'Docs':'Reference'})
        page=export_architecture(validate(doc))
        self.assertNotIn(title,page)
        payload=page.split('<script id="data" type="application/json">')[1].split('</script>')[0]
        data=json.loads(payload)
        self.assertEqual(data['project'],title)
        self.assertEqual(data['levels']['Docs']['description'],'Reference')
        self.assertEqual(data['levels']['']['edges'][0]['members'],[['A','包含','B']])
        self.assertEqual(data['nodes']['B']['incoming'],[['包含','A']])

    def test_project(self):
        from studio import project
        doc=project(' 行情 ')
        self.assertEqual(list(doc['entities']),['START'])
        doc['entities']['取得行情']=[400,80,'','']
        doc['relations'].append(['START','read','取得行情'])
        self.assertIn('START → read → 取得行情',brief(json.loads(json.dumps(doc))))
        self.assertEqual(doc['project'],'行情')
        doc['relations'][0].reverse()
        with self.assertRaises(ValueError):validate(doc)
        doc['relations'].clear()
        del doc['entities']['START']
        with self.assertRaises(ValueError):validate(doc)
        with self.assertRaises(ValueError):project(' ')


    def test_rename_and_description(self):
        from studio import demo,edit,dependencies
        d=demo()
        edit(d,'取得行情','解析價格','轉換小數')
        self.assertIn('解析價格',dependencies(d)['合併報表'])
        self.assertIn('轉換小數',brief(json.loads(json.dumps(d))))
        with self.assertRaises(ValueError):edit(d,'解析價格','取得產業','')

    def test_parallel(self):
        from studio import demo,dependencies,run_parallel
        from threading import Barrier
        barrier=Barrier(2,timeout=5)
        done=[]
        def task(k):
            if k in ('取得行情','取得產業'):barrier.wait()
            done.append(k)
        run_parallel(dependencies(demo()),task)
        self.assertEqual(done[0],'START')
        self.assertEqual(done[-1],'合併報表')
        self.assertCountEqual(done[1:3],['取得行情','取得產業'])

    def test_bad_graph(self):
        from studio import demo,link
        d=demo()
        link(d,'合併報表','取得行情')
        with self.assertRaises(ValueError):brief(d)
        d=demo()
        d['relations'].pop(0)
        with self.assertRaises(ValueError):brief(d)

    def test_examples(self):
        from studio import quotes,demo,description,dependencies
        for make in [quotes,demo]:
            d=validate(json.loads(json.dumps(make())))
            self.assertIn(d['summary'],brief(d))
            self.assertTrue(all(description(d,k) for k in d['entities'] if k!='START'))
            self.assertEqual(len(dependencies(d)),len(d['entities']))
        self.assertEqual(dependencies(quotes())['匯出 CSV'],['取得行情'])

    def test_deferred_titles(self):
        from studio import project,next_title,edit,link
        d=project('demo')
        for i in range(1,5):
            self.assertEqual(next_title(d),f'Entity {i}')
            d['entities'][next_title(d)]=[100,200,'','']
        link(d,'Entity 1','Entity 2')
        edit(d,'Entity 1','讀取','說明')
        self.assertEqual(d['relations'][0][0],'讀取')
        self.assertNotIn(next_title(d),d['entities'])

    def test_language_settings(self):
        import language, tempfile
        from pathlib import Path
        from unittest.mock import patch
        from studio import demo,brief
        with tempfile.TemporaryDirectory() as tmp, patch.object(language,'settings',Path(tmp)/'language.json'), patch.object(language,'active','zh-TW'):
            original=demo()
            language.active='en'
            language.save()
            language.active='zh-TW'
            language.load()
            self.assertIn('Build report',demo()['entities'])
            self.assertIn('合併報表',brief(original))
            self.assertIn('## Execution plan',brief(original))
            language.settings.write_text('invalid')
            language.load()
            self.assertIn('## 執行計畫',brief(original))


    def test_linked_pages(self):
        from studio import demo,export_pages,folder,full_md,edit,unpack_md,drop_node
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            d=demo()
            path=Path(tmp)/'graph.ail'
            out=folder(path)
            names,count=export_pages(d,out)
            self.assertEqual(count,5)
            self.assertEqual(export_pages(d,out)[1],0)
            a,b,c=list(d['entities'])[1:]
            for n in (a,b):
                self.assertIn(names[n],(out/'START.md').read_text(encoding='utf8'))
                self.assertIn(names[n],(out/names[c]).read_text(encoding='utf8'))
            file=out/names[a]
            self.assertIn(names[c],file.read_text(encoding='utf8'))
            with file.open('a',encoding='utf8') as f:f.write('補充 **timeout** 10s')
            d=json.loads(json.dumps(d))
            self.assertEqual(export_pages(d,out)[1],0)
            edit(d,a,a,'改這個節點')
            self.assertEqual(export_pages(d,out)[1],1)
            edit(d,a,'新名稱 / 非檔名','更新')
            self.assertEqual(export_pages(d,out)[0]['新名稱 / 非檔名'],names[a])
            self.assertIn('timeout',unpack_md(file)[1])
            self.assertIn('timeout',full_md(d,path))
            drop_node(d,'新名稱 / 非檔名')
            export_pages(d,out)
            self.assertTrue(file.exists())
            self.assertNotIn(names[a],(out/'INDEX.md').read_text(encoding='utf8'))

    def test_protect_documents(self):
        from studio import demo,export_pages,write_md
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'INDEX.md'
            p.write_text('custom',encoding='utf8')
            with self.assertRaises(ValueError):export_pages(demo(),p.parent)
            with self.assertRaises(ValueError):write_md(p,'replace','different')
            self.assertEqual(p.read_text(encoding='utf8'),'custom')
