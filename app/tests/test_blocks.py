import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from reader import BlockEditor, TEMPLATES
from studio import Studio, demo, export_pages, folder, unpack_md, validate


class BlockTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(str(error))
        self.addCleanup(self.root.destroy)
        self.root.geometry('680x480')

    def editor(self, source):
        block = BlockEditor(self.root, source)
        block.pack(fill='both', expand=True)
        self.root.update()
        return block

    def test_direct_edits(self):
        block = self.editor('## 服務\n- [ ] 驗收\n端點')
        t = block.text
        self.assertEqual(t.tk.call(t._w,'get','-displaychars','1.0','end-1c'),'服務\n驗收\n端點')
        block.rail_click(SimpleNamespace(x=52,y=block.hits[1][1]))
        self.root.update()
        self.assertIn('- [x] 驗收',block.value())
        t.mark_set('insert','2.end')
        block.enter(None)
        t.insert('insert','/api/v1')
        self.root.update()
        self.assertIn('- [ ] /api/v1',block.value())
        block.move_to(3,1)
        self.root.update()
        self.assertTrue(block.value().startswith('- [ ] /api/v1\n## 服務'))
        t.edit_undo()
        self.root.update()
        self.assertTrue(block.value().startswith('## 服務'))
        t.tag_add('sel','4.0','4.end')
        block.inline('**')
        self.root.update()
        self.assertTrue(block.value().endswith('**端點**'))

    def test_code_and_templates(self):
        fence = chr(96)*3
        code = fence+'python\n# heading\n/api/v1\n'+fence
        b = self.editor('前言\n'+code)
        b.move_to(3,1)
        self.root.update()
        self.assertEqual(b.value(),code+'\n前言')
        b.text.mark_set('insert','end-1c')
        b.template(TEMPLATES['架構決策 ADR'])
        self.root.update()
        self.assertIn('決策與理由',b.value())

    def test_round_trip(self):
        app = Studio(self.root)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'架構.ail'
            app.change(demo(),str(path))
            key = list(app.d['entities'])[1]
            app.sel = ('node',key)
            app.refresh()
            app.blocks.text.insert('end','\n- [x] 已完成')
            self.root.update()
            self.assertTrue(app.save())
            data = validate(json.loads(path.read_text(encoding='utf8')))
            self.assertIn('- [x] 已完成',data['entities'][key][2])
            names,_ = export_pages(data,folder(path))
            page = folder(path)/names[key]
            app.note_editor(page)
            self.root.update()
            win = next(w for w in self.root.winfo_children() if isinstance(w,tk.Toplevel))
            def descendants(w):
                for child in w.winfo_children():
                    yield child
                    yield from descendants(child)
            editor = next(w for w in descendants(win) if isinstance(w,BlockEditor))
            editor.text.insert('1.0','- [x] API 契約')
            next(w for w in descendants(win) if isinstance(w,tk.Button) and w['text']=='儲存').invoke()
            self.root.update()
            self.assertEqual(unpack_md(page)[1],'- [x] API 契約')
            self.assertEqual(export_pages(data,folder(path))[1],0)
