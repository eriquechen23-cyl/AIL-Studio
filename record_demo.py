"""Record the live Tk canvas in an isolated Xvfb display. Run from repo root."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import tkinter as tk
import studio

root = tk.Tk()
root.geometry("1260x800+0+0")
app = studio.Studio(root)
root.update()
app.change(studio.project("派車管理"))
app.ox, app.oy, app.z = 0, 20, .72
app.d['entities']['START'][:2] = [50, 315]
app.draw()
tmp = TemporaryDirectory()
args = []

def capture(delay):
    root.update()
    path = str(Path(tmp.name) / f"{len(args)}.png")
    run(["import", "-window", "root", path], check=True)
    args.extend(["-delay", str(delay), path])

def point(k, port=False):
    x,y=app.pos(k)
    return SimpleNamespace(x=x+app.z*studio.W*(1 if port else .5),y=y+app.z*studio.H*.5)

def add(k,x,y,desc):
    e=SimpleNamespace(x_root=app.c.winfo_rootx()+(x+104)*app.z,
                      y_root=app.c.winfo_rooty()+20+(y+52)*app.z)
    with patch.object(studio.sd,'askstring',return_value=k):
        app.create('Entity',e)
    capture(25)
    app.inputs['description'].insert('1.0',desc)
    app.apply()
    capture(85)

def wire(a,b,name):
    start,end=point(a,True),point(b)
    app.press(start)
    for i in range(1,6):
        app.move(SimpleNamespace(x=start.x+(end.x-start.x)*i/5,y=start.y+(end.y-start.y)*i/5))
        capture(9)
    app.release(end)
    app.inputs['name'].delete('1.0','end')
    app.inputs['name'].insert('1.0',name)
    app.apply()
    capture(55)

capture(65)
add("Truck",396,115,"從 PostgreSQL 讀取可用貨車")
add("Driver",396,515,"查詢可派遣的司機")
add("DispatchOrder",745,315,"兩份資料都備妥後，建立派車單。")
wire("START","Truck","查車")
wire("START","Driver","查人")
wire("Truck","DispatchOrder","貨車")
wire("Driver","DispatchOrder","司機")
app.press(point('DispatchOrder'))
app.cancel()
capture(130)
app.preview()
win=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
win.geometry('570x380+660+148')
for ms,delay in ((150,80),(750,80),(900,230)):
    root.after(ms,root.quit)
    root.mainloop()
    capture(delay)
root.destroy()
Path("docs").mkdir(exist_ok=True)
run(["convert",*args,"-loop","0","-layers","Optimize","docs/dispatch.gif"],check=True)
