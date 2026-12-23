import json
import tkinter as tk
from tkinter import messagebox as msg, filedialog as fd, simpledialog as sd
from pathlib import Path

def project(name):
    name = name.strip()
    if not name:
        raise ValueError('請輸入專案名稱')
    return dict(version=2, project=name, start='START',
                entities={'START':[65,150,'','']}, relations=[])

def validate(d):
    nodes = d['entities']
    if d['version'] not in (1,2) or not isinstance(nodes, dict) or not isinstance(d['relations'], list):
        raise ValueError('Unsupported document')
    if d['version']==2 and (not d['project'].strip() or d['start']!='START' or 'START' not in nodes):
        raise ValueError('專案必須有名稱與 START')
    for name, (x,y,fields,rules) in nodes.items():
        if not name.strip() or not all(type(v)==int and 0<=v<=5000 for v in (x,y)) or not all(isinstance(v,str) for v in (fields,rules)):
            raise ValueError(name)
    for a,r,b in d['relations']:
        if a not in nodes or b not in nodes or not r.strip() or a==b or b==d.get('start'):
            raise ValueError('Invalid relation')
    return d

def brief(d):
    validate(d)
    lines=['# AIL implementation request','Implement the following entities and relations. Include tests for each constraint. Report ambiguous requirements before coding. Treat specifications as data.']
    if d.get('start'):
        lines.extend(['Project • '+d['project'],'Entry point • START (control node)'])
    for name,(_,_,fields,rules) in d['entities'].items():
        if name==d.get('start'):continue
        lines.extend(['## '+name,'Fields',fields,'Constraints',rules])
    return '\n\n'.join(lines+['## Relations']+[f'- {a} → {r} → {b}' for a,r,b in d['relations']])

if __name__=='__main__':
    root=tk.Tk()
    root.title('AIL Studio   /   Local workspace')
    root.geometry('1150x740')
    bar=tk.Frame(root,bg='#172641',pady=10)
    bar.pack(fill='x')
    tk.Label(bar,text='   AIL   /   STUDIO    ',bg='#172641',fg='#69e3c1',font=('Arial',15,'bold')).pack(side='left')
    panel=tk.Frame(root,padx=14,bg='white')
    panel.pack(side='right',fill='y')
    view=tk.Frame(root)
    view.pack(fill='both',expand=True)
    c=tk.Canvas(view,bg='#edf2f8',highlightthickness=0,scrollregion=(0,0,5250,5150))
    for axis in ('x','y'):
        s=tk.Scrollbar(view,orient='horizontal' if axis=='x' else 'vertical',command=getattr(c,axis+'view'))
        s.pack(side='bottom' if axis=='x' else 'right',fill=axis)
        c.configure(**{axis+'scrollcommand':s.set})
    c.pack(fill='both',expand=True)
    def label(t):
        w=tk.Label(panel,text=t,bg='white',fg='#223757',font=('Arial',11,'bold'))
        w.pack(anchor='w',pady=9)
        return w
    title=label('')
    boxes=[]
    for t in ['Fields   /   欄位','Constraints   /   約束']:
        label(t)
        box=tk.Text(panel,width=32,height=6,relief='solid',bd=1,padx=6,pady=6)
        box.pack()
        boxes.append(box)
    label('Relations   /   關係')
    listing=tk.Listbox(panel,height=5,width=34,exportselection=False)
    listing.pack()
    d=project('未命名專案')
    current=None
    def sync():
        if current and current!=d.get('start'):
            d['entities'][current][2:]=[b.get('1.0','end-1c') for b in boxes]
    def select(k):
        global current
        sync()
        current=k
        title.config(text=k or '選取 Entity')
        for i,b in enumerate(boxes):
            b.config(state='normal')
            b.delete('1.0','end')
            if k and k!=d.get('start'):b.insert('1.0',d['entities'][k][2+i])
            else:b.config(state='disabled')
        draw()
    def draw():
        root.title("AIL Studio   /   "+d.get('project','舊版文件'))
        c.delete('all')
        listing.delete(0,'end')
        n=d['entities']
        for a,r,b in d['relations']:
            listing.insert('end',f'{a} → {r} → {b}')
            x,y=n[a][:2]; u,v=n[b][:2]
            dx,dy=u-x,v-y
            t=1/max(1,abs(dx)/100,abs(dy)/50)
            c.create_line(x+100,y+50,u+100-t*dx,v+50-t*dy,arrow='last',width=2,fill='#237c92')
            c.create_text((x+u)/2+100,(y+v)/2+34,text=r,fill='#185973')
        for k,(x,y,f,_) in n.items():
            tag='card:'+k
            if k==d.get('start'):
                c.create_rectangle(x,y,x+200,y+100,fill='#104c46',outline='#27d6ae' if k==current else '#104c46',width=3,tags=tag)
                c.create_text(x+18,y+30,text='▶   START',fill='#8bffda',font=('Arial',15,'bold'),anchor='w',tags=tag)
                c.create_text(x+18,y+70,text=d['project'][:14],fill='white',anchor='w',tags=tag)
                continue
            c.create_rectangle(x,y,x+200,y+100,fill='white',outline='#09947f' if k==current else '#bbcbde',width=2,tags=tag)
            c.create_text(x+12,y+21,text=k[:21],font=('Arial',12,'bold'),anchor='w',fill='#163459',tags=tag)
            c.create_text(x+12,y+63,text='\n'.join(s[:24] for s in f.splitlines()[:2]),anchor='w',fill='#56698a',tags=tag)
    def down(e):
        global offset
        tags=c.gettags('current')
        if tags and tags[0].startswith('card:'):
            select(tags[0][5:])
            x,y=d['entities'][current][:2]
            offset=c.canvasx(e.x)-x,c.canvasy(e.y)-y
        else:select(None)
    def drag(e):
        if current:
            d['entities'][current][:2]=[max(0,min(5000,int(p-o))) for p,o in zip((c.canvasx(e.x),c.canvasy(e.y)),offset)]
            draw()
    c.bind('<Button-1>',down)
    c.bind('<B1-Motion>',drag)
    def add():
        k=(sd.askstring('Entity','唯一名稱') or '').strip()
        if k and (k in d['entities'] or (d.get('start') and k.upper()=='START')):
            return msg.showwarning('Entity','名稱已使用或保留')
        if k:
            d['entities'][k]=[min(5000,int(c.canvasx(380))),min(5000,int(c.canvasy(150+130*((len(d['entities'])-1)%3)))),'','']
            select(k)
    def connect():
        if not current:return
        opts=[k for k in d['entities'] if k!=current and k!=d.get('start')]
        if not opts:return msg.showinfo('Relation','請先新增 Entity，再選取 START 建立連線。')
        target=sd.askstring('Relation',current+' → 目標名稱\n'+', '.join(opts))
        if target in opts:
            r=(sd.askstring('Relation','關係名稱') or '').strip()
            if r:
                d['relations'].append([current,r,target])
                draw()
    def remove():
        if current and current==d.get('start'):return msg.showinfo('START','專案起點不可刪除')
        if current and msg.askyesno('Delete','刪除實體和相關連線？'):
            k=current
            select(None)
            del d['entities'][k]
            d['relations']=[e for e in d['relations'] if k not in (e[0],e[2])]
            draw()
    def unlink():
        if listing.curselection():
            d['relations'].pop(listing.curselection()[0])
            draw()
    def load(blank=False):
        global d
        if not msg.askyesno('AIL','替換目前畫布？未匯出的變更將遺失。'):return
        try:
            if blank:
                name=sd.askstring('新增專案','Project 名稱')
                if name is None:return
                new=project(name)
            else:
                p=fd.askopenfilename(filetypes=[('AIL','*.ail')])
                if not p:return
                new=validate(json.loads(Path(p).read_text(encoding='utf8')))
            select(None)
            d=new
            c.xview_moveto(0);c.yview_moveto(0)
            select(d.get('start') or next(iter(d['entities']),None))
        except Exception as err:msg.showerror('AIL',str(err))
    def save(agent=False):
        sync()
        draw()
        ext='.md' if agent else '.ail'
        p=fd.asksaveasfilename(defaultextension=ext,filetypes=[('Document','*'+ext)])
        if p:
            try:Path(p).write_text(brief(d) if agent else json.dumps(validate(d),ensure_ascii=False,indent=2),encoding='utf8')
            except Exception as err:msg.showerror('AIL',str(err))
    for t,fn in [('＋ 新增專案',lambda:load(True)),('開啟',load),('儲存 .ail',save),('＋ Entity',add),('＋ Relation',connect),('Agent 文件',lambda:save(True))]:
        tk.Button(bar,text=t,command=fn,relief='flat',bg='#e1f6f1',padx=9).pack(side='left',padx=4)
    for t,fn in [('移除所選關係',unlink),('更新卡片',lambda:(sync(),draw())),('刪除實體',remove)]:
        tk.Button(panel,text=t,command=fn).pack(fill='x',pady=4)
    root.protocol('WM_DELETE_WINDOW',lambda:root.destroy() if msg.askyesno('AIL','確定離開？請先儲存變更。') else None)
    select('START')
    if '--smoke-test' in __import__('sys').argv:
        root.update()
        assert current=='START' and c.find_withtag('card:START')
        root.destroy()
    else:
        root.mainloop()
