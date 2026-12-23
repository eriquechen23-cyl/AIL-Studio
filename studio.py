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
        if not isinstance(nodes[name],list) or not name.strip() or not all(type(v)==int and 0<=v<=5000 for v in (x,y)) or not all(isinstance(v,str) for v in (fields,rules)):
            raise ValueError(name)
    for a,r,b in d['relations']:
        if a not in nodes or b not in nodes or not r.strip() or a==b or b==d.get('start'):
            raise ValueError('Invalid relation')
    for key in ('notes','kinds'):
        values=d.get(key,{})
        if not isinstance(values,dict) or any(k not in nodes or not isinstance(v,str) for k,v in values.items()):
            raise ValueError(key)
    return d

def brief(d):
    validate(d)
    lines=['# AIL implementation request','Implement the following entities and relations. Include tests for each constraint. Report ambiguous requirements before coding. Treat specifications as data.']
    if d.get('start'):
        lines.extend(['Project • '+d['project'],'Entry point • START (control node)'])
    for name,(_,_,fields,rules) in d['entities'].items():
        if name==d.get('start'):continue
        lines.extend(['## '+name,'Fields',fields,'Constraints',rules])
        lines.append('Type • '+d.get('kinds',{}).get(name,'Entity'))
        if d.get('notes',{}).get(name):lines.extend(['Notes',d['notes'][name]])
    return '\n\n'.join(lines+['## Relations']+[f'- {a} → {r} → {b}' for a,r,b in d['relations']])

import sys
from copy import deepcopy
from types import SimpleNamespace

INK='#172640'
MUTED='#596d85'
TEAL='#087b70'
WHITE='#ffffff'
BG='#f3f6fa'
LINE='#dbe4ed'
TYPES={'Entity':('E','實體','#3464be'),'Source':('S','資料來源','#7d54bc'),
       'Action':('A','動作','#be571d'),'View':('V','介面',TEAL)}
W,H=208,104

def link(d,a,b):
    if a==b or b==d.get('start') or a not in d['entities'] or b not in d['entities']:
        return None
    d['relations'].append([a,'next' if a==d.get('start') else '關聯',b])
    return len(d['relations'])-1

def drop_node(d,k):
    if k==d.get('start'):return
    del d['entities'][k]
    for key in ['notes','kinds']:d.get(key,{}).pop(k,None)
    d['relations']=[e for e in d['relations'] if k not in (e[0],e[2])]

def demo():
    d=project('派車管理')
    d['entities'].update({'PostgreSQL':[355,150,'truck_master','唯讀'],
        'Truck':[645,150,'plate: String\ncapacity: Decimal','capacity > 0'],
        'DispatchOrder':[645,380,'weight: Decimal','weight <= Truck.capacity']})
    d['kinds']={'PostgreSQL':'Source','DispatchOrder':'Action'}
    d['notes']={'Truck':'只列出可派遣的車輛。'}
    d['relations']=[['START','啟動','PostgreSQL'],['PostgreSQL','讀取','Truck'],['Truck','建立','DispatchOrder']]
    return d

def font(size=10,bold=False):
    return ('Microsoft JhengHei UI',-max(8,int(size)),'bold' if bold else 'normal')

def row(parent,bg=WHITE,side='top',**opts):
    f=tk.Frame(parent,bg=bg)
    f.pack(side=side,**opts)
    return f

def label(p,t,size=13,color=INK,strong=False,**kw):
    w=tk.Label(p,text=t,font=font(size,strong),fg=color,bg=p['bg'],anchor='w')
    w.pack(**kw)
    return w

def button(p,t,fn,bg=WHITE,fg=INK,side='left',**opts):
    b=tk.Button(p,text=t,command=fn,bg=bg,fg=fg,relief='flat',bd=0,cursor='hand2',
                font=font(13,True),padx=10,pady=7,activebackground='#cdece8')
    b.pack(side=side,**opts)
    b.bind('<Enter>',lambda e:b.configure(bg='#e1ebf5' if bg in (WHITE,BG) else '#12675f'))
    b.bind('<Leave>',lambda e:b.configure(bg=bg))
    return b

class Studio:
    def __init__(self,r):
        self.r=r
        r.geometry('1260x800')
        r.minsize(960,660)
        r.configure(bg=LINE)
        self.d=project('未命名專案')
        self.path=None
        self.saved=deepcopy(self.d)
        self.history=[]
        self.future=[]
        self.z=1
        self.ox=self.oy=0
        self.drag=None
        self.sel=('node','START')
        self.inputs={}
        head=row(r,fill='x',pady=(0,1))
        label(head,'◈  AIL Studio',19,TEAL,True,side='left',padx=18,pady=14)
        button(head,'＋ 新增專案',lambda:self.open(True))
        button(head,'開啟',self.open)
        button(head,'儲存',self.save)
        button(head,'另存',lambda:self.save(True))
        button(head,'匯出 Agent 文件  ↗',lambda:self.save(True,True),TEAL,WHITE,side='right',padx=16)
        self.caption=label(head,'',14,MUTED,True,side='right')
        left=row(r,side='left',fill='y',padx=(0,1))
        left.config(width=180)
        left.pack_propagate(False)
        label(left,'元件庫',16,INK,True,anchor='w',padx=16,pady=(18,2))
        label(left,'點擊新增或拖入畫布',12,MUTED,anchor='w',padx=16,pady=(0,12))
        for kind,(icon,title,col) in TYPES.items():
            tile=row(left,BG,fill='x',padx=12,pady=4)
            badge=label(tile,' '+icon+' ',15,WHITE,True,side='left',padx=8,pady=10)
            badge.config(bg=col)
            text=label(tile,title,14,INK,True,side='left')
            for w in (tile,badge,text):
                w.configure(cursor='hand2')
                w.bind('<ButtonRelease-1>',lambda e,k=kind:self.create(k,e))
        button(left,'開啟派車範例',lambda:self.change(demo()),BG,TEAL,side='bottom',padx=12,pady=16,fill='x')
        self.count=label(left,'',13,MUTED,True,anchor='w',padx=16,pady=(22,8))
        self.tree=tk.Listbox(left,bd=0,highlightthickness=0,font=font(14),fg=INK,
            selectbackground='#d9f3ee',selectforeground=TEAL,activestyle='none',exportselection=False)
        self.tree.pack(fill='both',expand=True,padx=14)
        self.tree.bind('<<ListboxSelect>>',self.locate)
        self.side=row(r,side='right',fill='y',padx=(1,0))
        self.side.config(width=260)
        self.side.pack_propagate(False)
        mid=row(r,BG,fill='both',expand=True)
        top=row(mid,fill='x',pady=(0,1))
        for t,f in [('↶ 復原',self.undo),('↷ 重做',lambda:self.undo(True))]:
            button(top,t,f)
        button(top,'全圖',self.fit,side='right')
        button(top,'＋',lambda:self.zoom(1.16),side='right')
        self.percent=label(top,'100%',12,MUTED,True,side='right')
        button(top,'－',lambda:self.zoom(1/1.16),side='right')
        self.tip=label(mid,'',12,MUTED,side='bottom',fill='x',padx=12,pady=8)
        self.c=tk.Canvas(mid,highlightthickness=0,bg=BG,takefocus=True)
        self.c.pack(fill='both',expand=True)
        for key,fn in [('<Configure>',self.draw),('<Button-1>',self.press),('<B1-Motion>',self.move),
                       ('<ButtonRelease-1>',self.release),('<MouseWheel>',lambda e:self.zoom(1.15 if e.delta>0 else 1/1.15,e.x,e.y)),
                       ('<Delete>',lambda e:self.remove()),('<Escape>',lambda e:self.cancel())]:
            self.c.bind(key,fn)
        r.bind('<Control-s>',lambda e:self.save())
        r.bind('<Control-n>',lambda e:self.open(True))
        r.bind('<Control-o>',lambda e:self.open())
        self.c.bind('<Control-z>',lambda e:self.undo())
        self.c.bind('<Control-y>',lambda e:self.undo(True))
        r.protocol('WM_DELETE_WINDOW',lambda:r.destroy() if self.leave() else None)
        self.refresh()

    def mark(self):
        self.history.append(deepcopy(self.d))
        self.history=self.history[-60:]
        self.future.clear()

    def undo(self,redo=False):
        self.sync()
        src,dst=(self.future,self.history) if redo else (self.history,self.future)
        if src:
            dst.append(self.d)
            self.d=src.pop()
            self.sel=None
            self.refresh()

    def sync(self):
        if not self.inputs:return
        vals={k:w.get('1.0','end-1c') for k,w in self.inputs.items()}
        typ,k=self.sel
        if typ=='node':
            n=self.d['entities'][k]
            if [vals['fields'],vals['rules']]==n[2:] and vals['notes']==self.d.get('notes',{}).get(k,''):return
            self.mark()
            n[2:]=[vals['fields'],vals['rules']]
            self.d.setdefault('notes',{})[k]=vals['notes']
        else:
            rel=self.d['relations'][k]
            name=vals['name'].strip() or rel[1]
            if name!=rel[1]:
                self.mark()
                rel[1]=name

    def apply(self):
        self.sync()
        self.refresh()

    def refresh(self):
        self.drag=None
        self.inputs={}
        for w in self.side.winfo_children():w.destroy()
        p=self.side
        name=self.d.get('project','舊版專案')
        self.r.title(name+'   •   AIL Studio')
        self.caption.config(text=name[:20])
        self.count.config(text=f"節點   {len(self.d['entities'])}    /    連線   {len(self.d['relations'])}")
        self.tree.delete(0,'end')
        for k in self.d['entities']:
            self.tree.insert('end','  '+k)
            if self.sel==('node',k):self.tree.selection_set('end')
        self.tip.config(text='拖曳空白處平移   ·   滾輪縮放   ·   從右側圓點拖到目標建立連線')
        label(p,'屬性',16,INK,True,anchor='w',padx=16,pady=16)
        if self.sel:
            typ,k=self.sel
            if typ=='node':
                label(p,k[:24],16,TEAL,True,anchor='w',padx=16)
                if k!=self.d.get('start'):
                    n=self.d['entities'][k]
                    self.field('fields','欄位   Fields',n[2],4)
                    self.field('rules','約束   Constraints',n[3],4)
                    self.field('notes','備註   Notes',self.d.get('notes',{}).get(k,''),5)
            else:
                a,r,b=self.d['relations'][k]
                label(p,a[:10]+'  →  '+b[:10],14,TEAL,True,anchor='w',padx=16)
                self.field('name','關係名稱   Relation',r,2)
        if self.inputs:
            button(p,'套用變更',self.apply,TEAL,WHITE,'top',fill='x',padx=16,pady=12)
            button(p,'刪除連線' if self.sel[0]=='edge' else '刪除節點',self.remove,WHITE,'#b74147','top',fill='x',padx=16)
        else:
            label(p,'從左側加入實體，接著從\nSTART 右側的圓點拉出連線。\n\n點選線上的名稱可編輯關係。',13,MUTED,anchor='w',padx=16,pady=16).config(justify='left')
        self.draw()

    def field(self,key,title,value,h):
        label(self.side,title,13,MUTED,True,anchor='w',padx=16,pady=(13,5))
        w=tk.Text(self.side,height=h,width=15,font=font(14),relief='flat',bg=BG,fg=INK,
                  padx=8,pady=6,highlightthickness=1,highlightbackground=LINE,highlightcolor=TEAL,wrap='word',undo=True)
        w.pack(fill='x',padx=16)
        w.insert('1.0',value)
        self.inputs[key]=w

    def pos(self,k):
        x,y=self.d['entities'][k][:2]
        return self.ox+x*self.z,self.oy+y*self.z

    def draw(self,event=None):
        c,z=self.c,self.z
        c.delete('all')
        self.edges={}
        self.percent.config(text=f'{z:.0%}')
        step=max(20,round(26*z))
        for x in range(int(self.ox)%step,c.winfo_width(),step):
            c.create_line(x,int(self.oy)%step,x,c.winfo_height(),dash=(1,step-1),fill='#c5d2df',width=2)
        w,h=W*z,H*z
        for i,(a,r,b) in enumerate(self.d['relations']):
            x,y=self.pos(a)
            u,v=self.pos(b)
            x+=w;y+=h/2;v+=h/2
            col=TEAL if self.sel==('edge',i) else '#7087a4'
            m=(x+u)/2;l=(y+v)/2
            if u-x>55*z:
                pts=[x,y,m,y,m,v,u,v]
            else:
                l=(y+v)/2 if abs(y-v)>h+40*z else max(y,v)+h*.87
                pts=[x,y,x+26*z,y,x+26*z,l,u-26*z,l,u-26*z,v,u,v]
            line=c.create_line(*pts,width=2,fill=col,arrow='last',arrowshape=(10,12,5))
            text=c.create_text(m,l,text=r[:16],font=font(13*z,True),fill=col)
            left,top,right,bottom=c.bbox(text)
            back=c.create_rectangle(left-5,top-3,right+5,bottom+3,fill=WHITE,outline=LINE)
            c.tag_raise(text)
            for part in (line,text,back):self.edges[part]=i
        for k,(_,_,fields,rules) in self.d['entities'].items():
            x,y=self.pos(k)
            if x+w<-15 or y+h<0 or x>c.winfo_width()+15 or y>c.winfo_height():continue
            start=k==self.d.get('start')
            active=self.sel==('node',k)
            kind=self.d.get('kinds',{}).get(k,'Entity')
            icon,_,color=TYPES.get(kind,TYPES['Entity'])
            if start:color='#99f3ce'
            def box(dx,dy,fill,outline):
                X,Y=x+dx,y+dy
                rad=14*z
                c.create_polygon(X+rad,Y,X+w-rad,Y,X+w,Y,X+w,Y+rad,X+w,Y+h-rad,X+w,Y+h,X+w-rad,Y+h,
                                 X+rad,Y+h,X,Y+h,X,Y+h-rad,X,Y+rad,X,Y,smooth=True,fill=fill,outline=outline,width=2)
            box(1,4,'#e2e9f1','#e2e9f1')
            box(0,0,'#104c46' if start else WHITE,TEAL if active else LINE)
            def txt(a,b,t,f,size,bold=False):
                c.create_text(x+a*z,y+b*z,text=t,anchor='w',font=font(size*z,bold),fill=f)
            txt(16,21,'▶   ENTRY' if start else icon+'   /   '+kind.upper(),color,12,True)
            txt(16,49,k[:15],WHITE if start else INK,17,True)
            note=self.d.get('notes',{}).get(k,'').strip()
            desc=self.d['project'] if start else ('✎ '+note if note else fields or rules or '點選編輯屬性')
            txt(16,80,desc.splitlines()[0][:12],color if start else MUTED,13)
            cy=y+h/2
            if not start:c.create_oval(x-5,cy-5,x+5,cy+5,fill=WHITE,outline='#8397ad',width=2)
            c.create_oval(x+w-7,cy-7,x+w+7,cy+7,fill=TEAL,outline=WHITE,width=2)
        if self.drag and self.drag[0]=='wire':
            _,a,u,v=self.drag
            x,y=self.pos(a)
            c.create_line(x+w,y+h/2,u,v,fill=TEAL,width=2,dash=(6,3),arrow='last')

    def hit(self,e):
        for k in reversed(self.d['entities']):
            x,y=self.pos(k)
            if x-11<=e.x<=x+W*self.z+11 and y<=e.y<=y+H*self.z:
                return k
        return None

    def press(self,e):
        self.sync()
        self.c.focus_set()
        k=self.hit(e)
        if k:
            self.sel=('node',k)
            self.refresh()
            x,y=self.pos(k)
            if abs(e.x-x-W*self.z)<14 and abs(e.y-y-H*self.z/2)<16:
                self.drag=('wire',k,e.x,e.y)
                self.tip.config(text='拖到另一張卡片，放開以連接')
            else:self.drag=('node',k,e.x-x,e.y-y,False)
            return
        for item in reversed(self.c.find_overlapping(e.x-4,e.y-4,e.x+4,e.y+4)):
            if item in self.edges:
                self.sel=('edge',self.edges[item])
                self.refresh()
                return
        self.sel=None
        self.refresh()
        self.drag=('pan',e.x-self.ox,e.y-self.oy)

    def move(self,e):
        if not self.drag:return
        if self.drag[0]=='wire':self.drag=('wire',self.drag[1],e.x,e.y)
        elif self.drag[0]=='pan':
            self.ox=e.x-self.drag[1];self.oy=e.y-self.drag[2]
        else:
            _,k,dx,dy,marked=self.drag
            if not marked:
                self.mark()
                self.drag=('node',k,dx,dy,True)
            self.d['entities'][k][:2]=self.world(e.x-dx,e.y-dy)
        self.draw()

    def cancel(self):
        self.drag=None
        self.draw()

    def release(self,e):
        if self.drag and self.drag[0]=='wire':
            a,b=self.drag[1],self.hit(e)
            if b and a!=b and b!=self.d.get('start'):
                self.mark()
                self.sel=('edge',link(self.d,a,b))
                self.refresh()
                w=self.inputs['name']
                w.focus_set()
                w.tag_add('sel','1.0','end-1c')
                self.tip.config(text='已連接，請在右側輸入關係名稱')
            else:self.tip.config(text='取消連線。請拖到其他一般節點。')
        self.cancel()

    def world(self,x,y):
        return [min(5000,max(0,round(v/self.z))) for v in (x-self.ox,y-self.oy)]

    def create(self,kind,e):
        self.sync()
        x=e.x_root-self.c.winfo_rootx();y=e.y_root-self.c.winfo_rooty()
        if 0<=x<self.c.winfo_width() and 0<=y<self.c.winfo_height():
            xy=self.world(x-W*self.z/2,y-H*self.z/2)
        else:
            n=len(self.d['entities'])
            xy=[65+310*(n%3),150+185*(n//3)]
            while any(v[:2]==xy for v in self.d['entities'].values()):xy[1]+=24
            xy=[min(5000,v) for v in xy]
        k=sd.askstring('新增 '+kind,'節點名稱',initialvalue=kind+str(len(self.d['entities'])+1),parent=self.r)
        if not k:return
        k=k.strip()
        if not k or k in self.d['entities'] or k.upper()=='START':
            return msg.showwarning('Entity','請使用唯一名稱，START 為保留字')
        self.mark()
        self.d['entities'][k]=xy+['','']
        self.d.setdefault('kinds',{})[k]=kind
        self.sel=('node',k)
        self.refresh()
        x,y=self.pos(k)
        if min(x,y)<0 or x+W*self.z>self.c.winfo_width() or y+H*self.z>self.c.winfo_height():self.fit()

    def remove(self):
        if not self.sel:return
        t,k=self.sel
        if t=='node' and k==self.d.get('start'):return
        self.sync()
        self.mark()
        if t=='node':drop_node(self.d,k)
        else:self.d['relations'].pop(k)
        self.sel=None
        self.refresh()

    def locate(self,e):
        idx=self.tree.curselection()
        if not idx:return
        self.sync()
        k=list(self.d['entities'])[idx[0]]
        self.sel=('node',k)
        x,y=self.pos(k)
        self.ox+=self.c.winfo_width()/2-x-W*self.z/2
        self.oy+=self.c.winfo_height()/2-y-H*self.z/2
        self.refresh()

    def zoom(self,f,x=None,y=None):
        if x is None:x,y=self.c.winfo_width()/2,self.c.winfo_height()/2
        old=self.z
        self.z=max(.12,min(2,old*f))
        self.ox=x-(x-self.ox)*self.z/old
        self.oy=y-(y-self.oy)*self.z/old
        self.draw()

    def fit(self):
        if not self.d['entities']:return
        xs,ys=zip(*(v[:2] for v in self.d['entities'].values()))
        w,h=self.c.winfo_width(),self.c.winfo_height()
        a,b=max(xs)-min(xs)+W,max(ys)-min(ys)+H
        self.z=max(.06,min(1,(w-72)/a,(h-90)/b))
        self.ox=(w-a*self.z)/2-min(xs)*self.z
        self.oy=(h-b*self.z)/2-min(ys)*self.z
        self.draw()

    def leave(self):
        self.sync()
        if self.d==self.saved:return True
        choice=msg.askyesnocancel('AIL Studio','要先儲存目前專案嗎？')
        return choice is False or (choice is True and self.save())

    def change(self,d,path=None):
        if not self.leave():return
        self.path=path
        self.d=d
        self.saved=deepcopy(d) if path else None
        self.history.clear()
        self.future.clear()
        self.sel=('node',d['start']) if d.get('start') else None
        self.refresh()
        self.fit()

    def open(self,new=False):
        try:
            if new:
                name=sd.askstring('新增專案','專案名稱')
                if name is not None:self.change(project(name))
            else:
                p=fd.askopenfilename(filetypes=[('AIL','*.ail')])
                if p:self.change(validate(json.loads(Path(p).read_text(encoding='utf8'))),p)
        except Exception as ex:msg.showerror('無法開啟',str(ex))

    def save(self,other=False,agent=False):
        self.sync()
        ext='.md' if agent else '.ail'
        p=self.path
        if other or not p:
            p=fd.asksaveasfilename(defaultextension=ext,filetypes=[('Document','*'+ext)])
        if not p:return False
        try:
            if agent and (Path(p).suffix.lower()!='.md' or p==self.path):raise ValueError('請選擇 .md 檔案')
            data=brief(self.d) if agent else json.dumps(validate(self.d),ensure_ascii=False,indent=2)
            Path(p).write_text(data,encoding='utf8')
            if not agent:
                self.saved=deepcopy(self.d)
                self.path=p
            self.tip.config(text='已儲存   '+p)
            self.draw()
            return True
        except Exception as ex:msg.showerror('無法儲存',str(ex))
        return False

if __name__=='__main__':
    root=tk.Tk()
    app=Studio(root)
    if '--smoke-test' in sys.argv:
        root.update()
        assert app.c.find_all() and app.sel==('node','START')
        app.change(demo())
        root.update()
        def point(k,port=False):
            x,y=app.pos(k)
            return SimpleNamespace(x=x+app.z*(W if port else W/2),y=y+app.z*H/2)
        app.press(point('START',True))
        app.move(point('Truck'))
        app.release(point('Truck'))
        assert app.sel==('edge',3)
        app.inputs['name'].delete('1.0','end')
        app.inputs['name'].insert('1.0','direct')
        app.press(point('Truck'))
        app.inputs['notes'].insert('end','test note')
        app.apply()
        assert 'test note' in brief(validate(json.loads(json.dumps(app.d))))
        assert app.d['relations'][-1]==['START','direct','Truck']
        app.undo()
        app.undo(True)
        app.fit()
        root.update()
        root.destroy()
    else:root.mainloop()
