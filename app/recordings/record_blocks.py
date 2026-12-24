"""Record only the two Studio client windows on Windows with Pillow >= 11.2."""
import tkinter as tk
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace
from PIL import ImageGrab
from ail_agent import build
from studio import Studio, BlockEditor


def descendants(w):
    for child in w.winfo_children():
        yield child
        yield from descendants(child)


def capture(window, delay):
    root.update()
    frame = ImageGrab.grab(window=window.winfo_id())
    assert frame.getbbox() and frame.width >= 900
    frames.append(frame)
    times.append(delay)


frames, times = [], []
root = tk.Tk()
app = Studio(root)
root.geometry('1100x700+0+0')
root.update()
plan = dict(project='訂單平台', nodes=[
    dict(title='訂單入口',folder='應用服務',description='檢查購物車與登入狀態。'),
    dict(title='保留庫存',folder='核心服務',after=['訂單入口'],description='## 庫存服務\n依商品編號保留數量。'),
    dict(title='計算運費',folder='核心服務',after=['訂單入口'],description='依重量與配送區域計價。'),
    dict(title='建立訂單',folder='應用服務',after=['計算運費','保留庫存'],description='確認訂單金額及庫存。')])
app.change(build(plan))
app.sel = ('node','保留庫存')
app.refresh()
app.fit()
capture(root,1700)
app.read_description()
win = next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
win.geometry('1100x700+0+0')
editor = next(w for w in descendants(win) if isinstance(w,BlockEditor))
t = editor.text
capture(win,950)
for line,kind in [('介面契約','## '),('POST /reservations',''),('輸入商品編號、數量與訂單編號。',''),
                  ('驗收條件','## '),('庫存不足時回傳 409。','- [ ] '),('重送同一筆訂單只扣一次。','- [ ] ')]:
    t.mark_set('insert','end-1c')
    t.insert('insert','\n')
    editor.set_type(kind)
    t.insert('insert',line)
    capture(win,650)
t.tag_add('sel','4.0','4.end')
editor.inline(chr(96))
capture(win,900)
editor.move_to(8,7)
capture(win,1100)
editor.rail_click(SimpleNamespace(x=52,y=next(y for i,y,_ in editor.hits if i==7)))
capture(win,1800)
next(w for w in descendants(win) if isinstance(w,tk.Button) and w['text']=='套用變更').invoke()
capture(root,2300)
root.destroy()
assert len({f.size for f in frames})==1
frames[0].save(Path('docs/blocks.gif'),save_all=True,append_images=frames[1:],duration=times,loop=0)
