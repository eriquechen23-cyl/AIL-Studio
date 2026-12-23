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

Path('docs').mkdir(exist_ok=True)
for make,name in [(studio.reading,'reading'),(studio.demo,'picnic')]:
    d=make()
    app.saved=app.d.copy()
    app.change(studio.project(d['project']))
    app.d['summary']=d['summary']
    app.d['entities']['START'][:2]=d['entities']['START'][:2]
    app.refresh()
    app.ox,app.oy,app.z=0,110,.76
    app.draw()
    args.clear()
    capture(155)
    for k,(x,y,desc,_) in d['entities'].items():
        if k!='START':add(k,x,y,desc)
    for a,r,b in d['relations']:wire(a,b,r)
    app.press(point(b))
    app.cancel()
    capture(150)
    app.preview()
    win=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
    win.geometry('570x380+660+148')
    for ms,delay in ((150,80),(750,80),(900,210)):
        root.after(ms,root.quit)
        root.mainloop()
        capture(delay)
    win.destroy()
    run(["convert",*args,"-loop","0","-layers","Optimize",f"docs/{name}.gif"],check=True)
root.destroy()
