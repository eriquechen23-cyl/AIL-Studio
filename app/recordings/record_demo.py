"""Record the live Tk canvas in an isolated Xvfb display. Run from repo root."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from subprocess import run
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import tkinter as tk
import studio
from unittest.mock import patch
import json, re

def handoff(name):
    csv=name=='quotes'
    output='quotes.csv' if csv else 'report.html'
    exported=Path(tmp.name)/'SPEC.md'
    with patch.object(studio.fd,'asksaveasfilename',return_value=str(exported)):
        assert app.save(True,True)
    assert app.d['project'] in exported.read_text(encoding='utf8')
    capture(105)
    spec=Path('examples',name+'.md').read_text(encoding='utf8')
    data=[json.loads(block) for block in re.findall(r'```json\n(.*?)\n```',spec,re.S)]
    entries=data[0]
    surface=tk.Canvas(root,width=1260,height=800,bg='#f2f6fa',highlightthickness=0)
    surface.place(x=0,y=0)
    dark='#172943'; teal='#007466'; soft='#546981'
    def rect(x,y,w,h,col):
        surface.create_rectangle(x,y,x+w,y+h,fill=col,outline='')
    def text(x,y,s,size=21,color=dark,bold=False):
        surface.create_text(x,y,text=s,anchor='w',font=studio.font(size,bold),fill=color)
    def page(step,title):
        surface.delete('all')
        rect(0,0,1260,84,dark)
        text(60,42,'AIL Studio    /    Codex',26,'white',True)
        text(900,42,'模擬操作   ·   虛構資料',21,'#86eed5',True)
        text(90,151,step,20,teal,True)
        text(90,211,title,36,dark,True)
        rect(90,265,1080,418,'white')
    page('01    /    上傳規格','在 Codex 附加 SPEC.md')
    text(135,318,'已匯出流程，補上實作需求與驗收條件',24,dark,True)
    rect(135,380,980,128,'#e9f1f7')
    text(170,442,'＋   選擇檔案      SPEC.md',25,teal,True)
    capture(110)
    for progress in [200,540,980]:
        rect(135,520,progress,6,teal)
        capture(18)
    text(135,593,'✓  附件已就緒     /     '+app.d['project'],23,teal,True)
    capture(110)
    page('02    /    送出指令','請 Codex 建立 Python 專案')
    text(138,324,'▤   SPEC.md',23,teal,True)
    text(138,402,'請依照附件實作完整專案，附上測試與 README。',25)
    capture(85)
    text(138,462,'執行 --demo，'+('匯出指定股票的收盤價 CSV。' if csv else '平行取得行情與產業，再產生互動報表。'),24)
    rect(915,573,198,65,teal)
    text(963,605,'送出  →',23,'white',True)
    capture(175)
    page('03    /    產生專案','Codex 建立檔案並執行示範')
    for i,filename in enumerate(['main.py','test_main.py','README.md']):
        text(140,316+i*54,'✓   '+filename,23,teal,True)
        capture(32)
    rect(136,485,990,150,dark)
    text(162,528,'$ python main.py --demo'+(' --codes 0002,0001,0002,9999' if csv else ''),20,'white')
    text(162,588,'→  '+output+'    /    2 筆資料',22,'#86eed5',True)
    capture(165)
    def result(group=None):
        page('04    /    成品預覽',output+'    ·    '+('收盤價資料表' if csv else '產業分類報表'))
        text(138,320,'交易日    2026-01-05',21,soft,True)
        if not csv:
            for i,g in enumerate(['全部','07','未分類']):
                x=690+i*142
                rect(x,294,130,52,teal if g==group else '#eff4fa')
                text(x+28,319,g,20,'white' if g==group else dark,True)
        xs=[140,310,515,723,937]
        rect(125,374,1000,62,'#e5edf5')
        for x,h in zip(xs,['代號','名稱','收盤價','成交股數']+([] if csv else ['產業代碼'])):text(x,405,h,20,soft,True)
        groups={} if csv else {v['公司代號']:v['產業別'] for v in data[1]}
        y=475
        for v in (entries[::-1] if csv else entries):
            cat=groups.get(v['Code'],'未分類')
            if group not in (None,'全部',cat):continue
            for x,value in zip(xs,[v['Code'],v['Name'],v['ClosingPrice'].replace('--',''),v['TradeVolume']]+([] if csv else [cat])):text(x,y,value,23,dark,True)
            y+=64
        text(139,633,'代號去重完成   ·   找不到 9999   ·   缺價留空' if csv else '兩份資料已合併   /   篩選條件：'+group,20,teal)
        text(90,736,'示意畫面，未實際連線 Codex 或證交所。',18,soft)
    if csv:
        result()
        capture(330)
    else:
        for g in ['全部','07','未分類','全部']:
            result(g)
            capture(150)
    surface.destroy()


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
    app.create('Entity',e)
    capture(65)
    app.inputs['title'].delete('1.0','end')
    app.inputs['title'].insert('1.0',k)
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
for make,name in [(studio.quotes,'quotes'),(studio.demo,'industry')]:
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
    handoff(name)
    run(["convert",*args,"-loop","0","-layers","Optimize",f"docs/{name}.gif"],check=True)
root.destroy()
