import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import code_map
import live_project
import studio


class CodeImportTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.src=self.root/'src'
        self.src.mkdir()
        self.canvas=self.root/'架構.ail'
        self.base=studio.folder(self.canvas)
        self.a=self.src/'a.py'
        self.b=self.src/'b.py'
        self.a.write_text('import b\nraise RuntimeError("never execute")\n')
        self.b.write_text('import a\ndef ping(): pass\n')

    def sync(self):
        return code_map.import_code(self.src,self.canvas,live_project.current(self.canvas))

    def test_incremental(self):
        code_map.import_code(self.src,self.canvas,preview=True)
        self.assertFalse(self.canvas.exists())
        d,r=self.sync()
        self.assertEqual(r['imports'],2)
        self.assertNotIn('wait_for_all',studio.brief(d))
        before={p:p.stat().st_mtime_ns for p in self.root.rglob('*.md')}
        with patch('code_map.python_facts',side_effect=AssertionError):
            self.assertEqual(self.sync()[1]['pages_updated'],0)
        self.b.write_text('import a\ndef pong(x): pass\n')
        d,r=self.sync()
        self.assertEqual(r['analyzed'],['b.py'])
        self.assertEqual(r['pages_updated'],1)
        self.assertIn('pong(x)',code_map.node_facts(d,'b.py'))
        for p,t in before.items():
            if d['file_ids']['b.py'] not in p.name:self.assertEqual(t,p.stat().st_mtime_ns)

    def test_preserve(self):
        d,r=self.sync()
        studio.edit(d,'a.py','入口','手動編輯')
        d['entities']['入口'][:2]=[700,300]
        d['folders'].append('分類')
        d['node_dirs']['入口']='分類'
        d['relations'].append(['入口','資料流','b.py'])
        info=d['code_map']['files']['a.py']
        info['agent']={'hash':info['hash'],'text':'原始說明'}
        live_project.write_canvas(self.canvas,d,r['revision'])
        p=self.base/studio.docs(d)[1]['入口']
        with next(self.base.rglob(p.name)).open('a',encoding='utf8') as f:f.write('我的補充')
        self.a.write_text('import b\ndef work(): pass\n')
        new,_=self.sync()
        self.assertEqual(new['relations'],d['relations'])
        self.assertEqual(new['entities']['入口'],[700,300,'手動編輯',''])
        self.assertEqual(studio.unpack_md(p)[1],'我的補充')
        self.assertIn('待複核',p.read_text(encoding='utf8'))
        self.a.rename(self.src/'renamed.py')
        new,_=self.sync()
        self.assertEqual(new['file_ids']['入口'],info['id'])
        self.b.unlink()
        new,_=self.sync()
        self.assertTrue(new['code_map']['files']['b.py']['missing'])
        self.assertIn('b.py',new['entities'])

    def test_conflicts(self):
        d,r=self.sync()
        original=self.canvas.read_bytes()
        with self.assertRaises(ValueError):code_map.import_code(self.src,self.canvas,'stale')
        self.b.write_text('def broken(')
        with self.assertRaises(SyntaxError):self.sync()
        self.b.write_text('def good(): pass')
        p=self.base/studio.docs(d)[1]['b.py']
        p.write_text('manual replacement')
        with self.assertRaises(ValueError):self.sync()
        self.assertEqual(p.read_text(),'manual replacement')
        self.assertEqual(self.canvas.read_bytes(),original)

    def test_relative_imports(self):
        sub=self.src/'pkg'
        sub.mkdir()
        (sub/'mod.py').write_text('from . import util\n')
        (sub/'util.py').write_text('class X: pass')
        (sub/'main.ts').write_text('import {x} from "./other";')
        (sub/'other.ts').write_text('export const x = 1;')
        (self.src/'.venv').mkdir()
        (self.src/'.venv'/'broken.py').write_text('bad syntax!')
        d,r=self.sync()
        files=d['code_map']['files']
        self.assertEqual(files['pkg/mod.py']['refs'],['pkg/util.py'])
        self.assertEqual(files['pkg/main.ts']['refs'],['pkg/other.ts'])
        self.assertEqual(r['modules'],6)

    def test_import_and_refresh_in_studio(self):
        try:window=studio.tk.Tk()
        except studio.tk.TclError as e:self.skipTest(str(e))
        self.addCleanup(window.destroy)
        app=studio.Studio(window)
        with patch.object(studio.fd,'askdirectory',return_value=str(self.src)), \
             patch.object(studio.fd,'asksaveasfilename',return_value=str(self.canvas)), \
             patch.object(studio.msg,'showerror',side_effect=AssertionError):
            app.import_source()
            window.update()
            self.assertEqual(len(code_map.edges(app.d)),2)
            app.sel=('node','a.py')
            app.refresh()
            app.blocks.text.insert('end','我的註解')
            self.a.write_text('import b\ndef new_api():pass')
            app.preview_btn.invoke()
            window.update()
            self.assertIn('new_api',code_map.node_facts(app.d,'a.py'))
            self.assertEqual(app.blocks.value(),'我的註解')
