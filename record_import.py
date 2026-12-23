"""Record a live Windows walkthrough using an isolated copy of the tracked source."""
import subprocess
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from PIL import ImageGrab
import studio


def record(tmp):
    src = tmp / 'AIL-Studio'
    for name in subprocess.check_output(['git', 'ls-files', '-z', '*.py']).decode().split('\0'):
        if name:
            (src/name).parent.mkdir(parents=True, exist_ok=True)
            (src/name).write_bytes(Path(name).read_bytes())
    canvas = tmp / 'Architecture.ail'
    root = tk.Tk()
    banner = tk.Label(root, bg='#102943', fg='white', font=studio.font(22, True),
                      anchor='w', padx=24, pady=14)
    banner.pack(fill='x')
    app = studio.Studio(root)
    root.geometry('1180x780+0+0')
    frames, durations = [], []

    def capture(title, ms=1700):
        banner.config(text=title)
        root.update()
        frames.append(ImageGrab.grab(window=root.winfo_id()))
        durations.append(ms)

    app.directory_button.configure(bg=studio.TEAL, fg='white')
    capture('01    選擇「匯入目錄」 → 「匯入既有程式專案」')
    app.directory_button.configure(bg='white', fg=studio.INK)
    with patch.object(studio.fd, 'askdirectory', return_value=str(src)), \
         patch.object(studio.fd, 'asksaveasfilename', return_value=str(canvas)):
        app.import_source()
    app.fit()
    count = len(app.d['code_map']['files'])
    capture(f'02    掃描 AIL Studio 的 {count} 個模組，建立架構圖和分檔文件', 2400)
    key = 'language.py'
    app.tree.selection_set(app.d['file_ids'][key])
    capture('03    選取 language.py，查看哪些模組引用它')
    assert app.sel == ('node',key)
    note = '新增語系時，請確認舊版設定仍可讀取。'
    for text in ['## 人工筆記\n',note[:7],note[7:]]:
        app.blocks.text.insert('end',text)
        capture('04    在節點補上人工筆記', 520)
    app.apply()
    app.preview_btn.invoke()
    folder = studio.folder(canvas)
    before = {p:p.stat().st_mtime_ns for p in folder.rglob('*.md')}
    capture('04    儲存筆記並更新文件，留下比較基準')
    change = 'def supported_locales():\n    return ("zh-TW", "en")'
    with (src/key).open('a',encoding='utf8') as f:
        f.write('\n\n'+change+'\n')
    code = tk.Label(app.c, text='language.py    +\n\n'+change, justify='left', bg='#102943',
                    fg='#81ffdf', font=('Consolas',-18), padx=20, pady=20)
    code.place(relx=.5,rely=.5,anchor='center')
    capture('05    只修改原始碼副本裡的 language.py，新增一個函式',2300)
    code.destroy()
    app.preview_btn.configure(bg='#275bc1')
    capture('06    按左側「更新程式架構」',1200)
    app.preview_btn.invoke()
    changed = [p for p,t in before.items() if p.stat().st_mtime_ns!=t]
    assert len(changed)==1
    body = changed[0].read_text(encoding='utf8')
    assert 'supported_locales' in body and note in body
    assert '解析 1' in app.tip['text']
    capture('07    只重新解析 1 個模組，更新 1 份文件',2200)
    pane = next(w for w in app.side.winfo_children() if type(w) is studio.Reader)
    pane.text.yview_moveto(1)
    capture('08    新函式已列入文件，下方的人工筆記也保留了',3000)
    app.preview_btn.invoke()
    assert '文件更新 0' in app.tip['text']
    capture('09    沒有新變更時，再次更新會跳過所有文件',2300)
    root.destroy()
    frames[0].save('docs/import.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as temp:
        record(Path(temp))
