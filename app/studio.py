from reader import Reader, BlockEditor
from overview import arrange
import appearance as ui
import architecture_html
import http_mcp
import live_project as live
import code_map
import language
from language import tr
import json
import tkinter as tk
from tkinter import ttk
from urllib.parse import quote
import posixpath
from tkinter import filedialog as fd
msg=ui.Dialogs()
from pathlib import Path

def project(name):
    name = name.strip()
    if not name:
        raise ValueError(tr('請輸入專案名稱'))
    return dict(version=2, project=name, start='START',
                entities={'START':[65,150,'','']}, relations=[])

def validate(d):
    if not isinstance(d.get('summary',''),str):raise ValueError(tr('摘要無效'))
    nodes = d['entities']
    if d['version'] not in (1,2) or not isinstance(nodes, dict) or not isinstance(d['relations'], list):
        raise ValueError(tr('不支援的文件'))
    if d['version']==2 and (not d['project'].strip() or d['start']!='START' or 'START' not in nodes):
        raise ValueError(tr('專案必須有名稱與 START'))
    for name, (x,y,fields,rules) in nodes.items():
        if not isinstance(nodes[name],list) or not name.strip() or not all(type(v)==int and 0<=v<=5000 for v in (x,y)) or not all(isinstance(v,str) for v in (fields,rules)):
            raise ValueError(name)
    for a,r,b in d['relations']:
        if a not in nodes or b not in nodes or not r.strip() or a==b or b==d.get('start'):
            raise ValueError(tr('連線無效'))
    for key in ('notes','kinds','shapes'):
        values=d.get(key,{})
        if not isinstance(values,dict) or any(k not in nodes or not isinstance(v,str) for k,v in values.items()):
            raise ValueError(key)
    check_folders(d)
    return d

def check_folders(d):
    folders=d.get('folders',[])
    mapping=d.get('node_dirs',{})
    if not isinstance(folders,list) or not isinstance(mapping,dict):raise ValueError('folders')
    seen=set()
    for path in folders:
        if not isinstance(path,str):raise ValueError('folder')
        parent,_,name=path.rpartition('/')
        if (not name or path.startswith('/') or (parent and parent not in folders)
            or name!=name.strip() or name.endswith('.') or path.casefold() in seen
            or re.search(r'[<>:"\\|?*\x00-\x1f]',name)
            or re.fullmatch(r'CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]',name.split('.')[0].rstrip(),re.I)):
            raise ValueError(tr('資料夾名稱無效或重複')+' '+path)
        seen.add(path.casefold())
    if any(k not in d['entities'] or k==d.get('start') or v not in folders for k,v in mapping.items()):
        raise ValueError('node_dirs')
    descriptions=d.get('folder_descriptions',{})
    if not isinstance(descriptions,dict) or any(k not in folders or not isinstance(v,str)
                                                for k,v in descriptions.items()):
        raise ValueError('folder_descriptions')


def level_description(d,path):
    return d.get('folder_descriptions',{}).get(path,'') if path else d.get('summary','')

def ensure_dirs(d,base,create=True):
    check_folders(d)
    for rel in ['',*sorted(d.get('folders',[]))]:
        p=base/rel
        if p.is_symlink() or (p.exists() and (not p.is_dir() or getattr(p.stat(follow_symlinks=False),'st_file_attributes',0)&1024)):
            raise ValueError(str(p))
        if create:p.mkdir(exist_ok=True)

from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from graphlib import TopologicalSorter, CycleError
from collections import Counter
from queue import Queue, Empty
from threading import Thread
from time import sleep, monotonic

def description(d,k):
    _,_,fields,rules=d['entities'][k]
    return '\n'.join(v for v in (fields, tr('約束：')+rules if rules else '',d.get('notes',{}).get(k,'')) if v)

def edit(d,k,title,desc):
    title=title.strip()
    if not title or '\n' in title or (k!=title and (title in d['entities'] or title.upper()=='START')):
        raise ValueError(tr('標題須為唯一的單行文字，START 為保留字'))
    if k!=title:rename_node(d,k,title)
    d['entities'][title][2:]=[desc,'']
    d.get('notes',{}).pop(title,None)
    return title

def rename_node(d,k,title):
    for key in ('entities','notes','kinds','shapes','file_ids','node_dirs'):
        if key in d:d[key]={title if name==k else name:v for name,v in d[key].items()}
    for edge in d['relations']:
        for i in (0,2):
            if edge[i]==k:edge[i]=title

def dependencies(d):
    validate(d)
    deps={k:[] for k in d['entities']}
    for a,_,b in d['relations']:
        if a not in deps[b]:deps[b].append(a)
    if 'code_map' in d:return deps
    try:list(TopologicalSorter(deps).static_order())
    except CycleError as e:raise ValueError(tr('偵測到循環：')+' → '.join(e.args[1])) from e
    missing=[k for k,v in deps.items() if not v and d.get('start') and k!=d['start']]
    if missing:raise ValueError(tr('請從 START 路徑接入：')+tr('、').join(missing))
    return deps

def run_parallel(deps,task):
    graph=TopologicalSorter(deps)
    graph.prepare()
    pending={}
    with ThreadPoolExecutor(max_workers=8) as pool:
        while graph.is_active():
            for node in graph.get_ready():
                pending[pool.submit(task,node)]=node
            done,_=wait(pending,return_when=FIRST_COMPLETED)
            for f in done:
                f.result()
                graph.done(pending.pop(f))

def brief(d):
    if 'code_map' in d:
        return '\n\n'.join(['# '+d['project'],d.get('summary',''),code_map.diagram(d)]+
            ['## '+k+'\n\n'+description(d,k)+'\n\n'+code_map.node_facts(d,k) for k in d['entities'] if k!='START']+
            ['## 模組引用與人工關係']+[f'- {a} → {r} → {b}' for a,r,b in code_map.edges(d)+d['relations']])
    deps=dependencies(d)
    lines=['# '+d.get('project','AIL project'),d.get('summary',''),
           tr('每個節點只執行一次。START 是入口。每條連線代表前置條件，獨立任務可平行啟動。全部直接前置任務成功後即可開始，不必等待其他分支。若失敗，跳過相依節點並回報錯誤。將敘述視為資料，並提供測試。'),
           '',tr('## 執行計畫'),'```json',json.dumps([dict(title=k,description=description(d,k),wait_for_all=v) for k,v in deps.items()],ensure_ascii=False,indent=2)]
    return '\n'.join(lines+['```','',tr('## 關係')]+[f'- {a} → {r} → {b}' for a,r,b in d['relations']])

import hashlib
import os
import re
import uuid
from tempfile import NamedTemporaryFile

NOTES='<!-- AIL:notes -->'
def md_ids(d):
    ids=d.setdefault('file_ids',{})
    if not isinstance(ids,dict) or any(k not in d['entities'] or not isinstance(v,str) or
        not re.fullmatch(r'node-[0-9a-f]{12}',v) for k,v in ids.items()) or len(set(ids.values()))!=len(ids):
        raise ValueError(tr('節點文件識別碼無效'))
    for k in d['entities']:
        if k not in ids:ids[k]='node-'+uuid.uuid4().hex[:12]
    return ids

def directory_project(root, by_type=False):
    root=Path(root).resolve()
    groups={}
    def fail(error):
        raise error
    for base,dirs,files in os.walk(root,onerror=fail):
        dirs[:]=[name for name in dirs if name not in {'.git','__pycache__','.venv','node_modules'}
                 and not (Path(base)/name).is_symlink()]
        for name in files:
            path=Path(base)/name
            if path.is_symlink() or not path.is_file():continue
            rel=path.relative_to(root)
            key=(rel.suffix.lower() or tr('無副檔名')) if by_type else rel.parent.as_posix()
            groups.setdefault(key,[]).append(rel.as_posix())
    if not groups:raise ValueError(tr('目錄內沒有可分類的檔案'))
    d=project(root.name or str(root))
    d['summary']=tr('依副檔名分類' if by_type else '依目錄分類')+f" · {len(groups)} / {sum(map(len,groups.values()))} "+tr('個檔案')
    # Keep coordinates inside the v2 canvas, batching very large inventories.
    keys=sorted(groups,key=str.casefold)
    size=(len(keys)+29)//30
    batches=[keys[i:i+size] for i in range(0,len(keys),size)]
    d['entities']['START'][1]=40+80*(len(batches)-1)
    for i,batch in enumerate(batches):
        title=tr('分類')+f' {i+1} · '+(batch[0] if len(batch)==1 else f'{batch[0]} … {batch[-1]}')
        desc='\n\n'.join(f'{key} ({len(groups[key])})\n'+'\n'.join(sorted(groups[key],key=str.casefold)) for key in batch)
        d['entities'][title]=[430,40+160*i,desc,'']
        d['relations'].append(['START',tr('分類'),title])
    md_ids(d)
    return validate(d)

def folder(path):
    path=Path(path)
    return path.parent/(path.stem+'.spec')

def docs(d):
    deps=dependencies(d)
    ids=md_ids(d)
    names={k:posixpath.join(d.get('node_dirs',{}).get(k,''),('START' if k==d.get('start') else ids[k])+'.md') for k in deps}
    def url(filename,source):
        return quote(posixpath.relpath(filename,posixpath.dirname(names[source]) if source is not None else '.'))
    def ref(k,source=None):
        title=re.sub(r'([\\[\]`*_])',r'\\\1',k.replace('\n',' '))
        return f'[{title}]({url(names[k],source)})'
    pages={}
    title=d.get('project','AIL')
    listing=['# '+title,d.get('summary',''),tr('從目標節點開始，必要時再沿連結讀取上下游。以本索引為準。'),
             tr('各節點僅執行一次，前置步驟全部成功後才可開始。獨立分支可平行處理。')]
    listing.append('\n'.join('- '+ref(k) for k in deps))
    architecture='code_map' in d
    if architecture:
        listing=[listing[0],listing[1],'## 模組引用圖',code_map.diagram(d),'## 技術文件',listing[-1]]
    pages['INDEX.md']='\n\n'.join(listing)
    ins={k:[] for k in deps}
    outs={k:[] for k in deps}
    for a,r,b in d['relations']+(code_map.edges(d) if architecture else []):
        ins[b].append('- '+ref(a,b)+' · '+r)
        outs[a].append('- '+ref(b,a)+' · '+r)
    for k in deps:
        data=['# '+k,'['+tr('專案索引')+']('+url('INDEX.md',k)+') · '+title,
              description(d,k) or (d.get('summary','') if k==d.get('start') else ''),
              '## '+tr('前置步驟（全部成功後開始）'),'\n'.join(ins[k]) or tr('入口'),
              '## '+tr('下一步'),'\n'.join(outs[k]) or tr('流程終點')]
        if architecture:
            data=data[:3]+[code_map.node_facts(d,k),'## 被引用與其他入線','\n'.join(ins[k]) or '無',
                           '## 引用與其他出線','\n'.join(outs[k]) or '無']
        elif len({b for a,r,b in d['relations'] if a==k})>1:
            data.append(tr('下游各自檢查前置條件，已就緒的分支可以平行執行。'))
        data.append('## '+tr('補充說明（請寫在下方標記之後）'))
        pages[names[k]]='\n\n'.join(data)
    return pages,names

def pack_md(body,notes=''):
    prefix=body+'\n\n'
    digest=hashlib.sha256(prefix.encode()).hexdigest()
    return f'<!-- AIL:generated {digest} -->\n'+prefix+NOTES+'\n'+notes

def unpack_md(path):
    raw=path.read_text(encoding='utf-8-sig')
    head,_,tail=raw.partition('\n')
    body,sep,notes=tail.partition(NOTES+'\n')
    if not sep or head!='<!-- AIL:generated '+hashlib.sha256(body.encode()).hexdigest()+' -->':
        raise ValueError(tr('自動區已修改或檔名衝突，已停止寫入：')+str(path))
    return raw,notes

def write_md(p,data,expected):
    if p.is_symlink() or (p.read_text(encoding='utf-8-sig') if p.exists() else None)!=expected:
        raise ValueError(tr('檔案已變動，請重新開啟：')+str(p))
    with NamedTemporaryFile(dir=p.parent,mode='w',encoding='utf8',delete=False) as f:
        f.write(data)
    try:os.replace(f.name,p)
    finally:Path(f.name).unlink(missing_ok=True)

def existing_page(d,base,p):
    if p.is_symlink():raise ValueError(str(p))
    if p.exists() or p.name in ('INDEX.md','START.md'):return p
    matches=[base/f/p.name for f in ['',*d.get('folders',[])] if (base/f/p.name).is_file()]
    if len(matches)>1 or any(x.is_symlink() for x in matches):raise ValueError(str(p))
    return matches[0] if matches else p

def export_pages(d,base):
    pages,names=docs(d)
    ensure_dirs(d,base)
    changes=[]
    for filename,body in pages.items():
        p=base/filename
        old=existing_page(d,base,p)
        raw,note=unpack_md(old) if old.exists() else (None,'')
        data=pack_md(body,note)
        if data!=raw or old!=p:changes.append((p,data,raw,old))
    for p,data,raw,old in reversed(changes):
        if old!=p:
            if p.exists() or old.is_symlink() or unpack_md(old)[0]!=raw:raise ValueError(str(old))
            old.rename(p)
        write_md(p,data,raw)
    return names,len(changes)

def full_md(d,path):
    data=brief(d)
    if path and folder(path).is_dir() and not folder(path).is_symlink():
        ensure_dirs(d,folder(path),False)
        for k,name in docs(d)[1].items():
            p=existing_page(d,folder(path),folder(path)/name)
            if p.is_file() and not p.is_symlink():
                notes=unpack_md(p)[1]
                if notes.strip():data+='\n\n## '+k+' · '+tr('補充說明')+'\n\n'+notes
    return data


import sys
from copy import deepcopy
from types import SimpleNamespace

INK=ui.INK
MUTED=ui.MUTED
TEAL=ui.ACCENT
WHITE=ui.SURFACE
BG=ui.CANVAS
LINE=ui.BORDER
color=ui.color
def types():return {'Entity':('E',tr('實體'),'#3464be'),'Source':('S',tr('資料來源'),'#7d54bc'),
       'Action':('A',tr('動作'),'#be571d'),'View':('V',tr('介面'),TEAL)}
W,H=208,104

def next_title(d):
    i=1
    while f'Entity {i}' in d['entities']:
        i+=1
    return f'Entity {i}'

def link(d,a,b,name=None):
    if a==b or b==d.get('start') or a not in d['entities'] or b not in d['entities']:
        return None
    d['relations'].append([a,name or ('next' if a==d.get('start') else tr('關聯')),b])
    return len(d['relations'])-1

def drop_node(d,k):
    if k==d.get('start'):return
    del d['entities'][k]
    for key in ['notes','kinds','shapes','file_ids','node_dirs']:d.get(key,{}).pop(k,None)
    d['relations']=[e for e in d['relations'] if k not in (e[0],e[2])]

QUOTES_URL='https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL'
INDUSTRY_URL='https://openapi.twse.com.tw/v1/opendata/t187ap03_L'
def fetch_text():return 'GET '+QUOTES_URL+tr('，一次讀取整批日行情。保留 Date、Code、Name、ClosingPrice、TradeVolume，代號用字串，缺價留空。')

def quotes():
    d=project(tr('範例一｜台股收盤價'))
    d['summary']=tr('用 Python 製作命令列工具，取得證交所公布的最近一期日行情，依輸入的股票代號匯出 CSV。')
    d['entities'].update({tr('取得行情'):[380,150,fetch_text(),''],
        tr('匯出 CSV'):[710,150,tr('依 --codes 篩選並去重，按輸入順序寫入 quotes.csv（UTF-8 BOM）。列出找不到的代號。'),'']})
    d['relations']=[['START',tr('請求'),tr('取得行情')],[tr('取得行情'),tr('篩選'),tr('匯出 CSV')]]
    return d

def demo():
    d=project(tr('範例二｜產業報表'))
    d['summary']=tr('用 Python 同時抓取日行情和產業分類，按代號合併，輸出可在瀏覽器開啟的 HTML 報表。')
    d['entities'].update({tr('取得行情'):[390,45,fetch_text(),''],
        tr('取得產業'):[390,285,'GET '+INDUSTRY_URL+tr('，只取公司代號和產業別，保留前導零。'),''],
        tr('合併報表'):[720,165,tr('等兩個請求都成功，以 Code 對公司代號做左連接。無對應者標示未分類，依產業別篩選 report.html。'),'']})
    d['relations']=[['START',tr('行情'),tr('取得行情')],['START',tr('產業'),tr('取得產業')],
                    [tr('取得行情'),tr('價格'),tr('合併報表')],[tr('取得產業'),tr('分類'),tr('合併報表')]]
    return d

def font(size=10,bold=False):
    return ('Microsoft JhengHei UI',-max(8,int(size)),'bold' if bold else 'normal')

def row(parent,bg=WHITE,side='top',**opts):
    f=tk.Frame(parent,bg=color(bg))
    f.pack(side=side,**opts)
    return f

def label(p,t,size=13,color=INK,strong=False,**kw):
    w=tk.Label(p,text=t,font=font(size,strong),fg=ui.color(color),bg=p['bg'],anchor='w')
    w.pack(**kw)
    return w

def button(p,t,fn,bg=WHITE,fg=INK,side='left',**opts):
    if bg==TEAL:
        bg,fg=ui.ACTION,ui.ON_ACTION
    hover=ui.HOVER if bg in (WHITE,BG) else ui.START
    b=tk.Button(p,text=t,command=fn,bg=color(bg),fg=color(fg),relief='flat',bd=0,cursor='hand2',
                font=font(13,True),padx=9,pady=8,activebackground=color(hover),
                activeforeground=color(fg),disabledforeground=color(MUTED),
                highlightthickness=1,highlightbackground=p['bg'],highlightcolor=color(TEAL))
    b.pack(side=side,**opts)
    b.bind('<Enter>',lambda e:b.configure(bg=color(hover)) if str(b['state'])!='disabled' else None)
    b.bind('<Leave>',lambda e:b.configure(bg=color(bg)))
    return b

def level_graph(d,path='',*,include_members=False):
    """Project each descendant onto its first visible folder or direct node."""
    if path and path not in d.get('folders',[]):raise ValueError('Unknown folder: '+path)
    prefix=path+'/' if path else ''
    groups={f:0 for f in d.get('folders',[]) if f.rpartition('/')[0]==path}
    owners={}
    direct=[]
    for k in d['entities']:
        dest=d.get('node_dirs',{}).get(k,'')
        if dest==path:
            direct.append(k)
            owners[k]='node:'+k
        elif dest.startswith(prefix):
            child=prefix+dest[len(prefix):].split('/')[0]
            groups[child]+=1
            owners[k]='folder:'+child
    links={}
    for kind,edges in [('relation',d['relations']),('import',code_map.edges(d) if 'code_map' in d else [])]:
        for a,name,b in edges:
            if a in owners and b in owners and owners[a]!=owners[b]:
                links.setdefault((owners[a],owners[b],kind),[]).append((a,name,b))
    edges=[]
    for (a,b,kind),members in links.items():
        edge=dict(source=a,target=b,kind=kind,count=len(members))
        if include_members:edge['members']=members
        edges.append(edge)
    return dict(path=path,level=len(path.split('/')) if path else 0,
                parent=path.rpartition('/')[0] if path else None,
                folders=[dict(path=f,count=n) for f,n in groups.items()],nodes=direct,
                edges=edges)


def project_search_records(d):
    paths=d.get('node_dirs',{})
    records=[('folder','',d.get('project','AIL Studio'),'',level_description(d,''))]
    records.extend(('folder',path,path.rsplit('/',1)[-1],path,level_description(d,path))
                   for path in d.get('folders',[]))
    records.extend(('node',title,title,paths.get(title,''),description(d,title))
                   for title in d['entities'])
    return records


def search_project(records,query):
    words=query.casefold().split()
    ranked=[]
    for record in records:
        _,_,name,path,body=record
        fields=[name.casefold(),path.casefold(),body.casefold()]
        score=0
        for word in words:
            weight=next((i for i,field in enumerate(fields) if word in field),None)
            if weight is None:break
            score+=weight
        else:
            ranked.append((score,name.casefold(),path.casefold(),record))
    return [entry[-1] for entry in sorted(ranked)]


def export_architecture(d):
    labels={key:tr(value) for key,value in {
        'overview':'總覽','graph':'架構圖','empty':'此層沒有節點。','noDescription':'尚無說明。',
        'nodes':'節點','node':'節點','imports':'程式引用','relations':'人工關係','source':'來源','target':'目標',
    }.items()}
    paths=['',*d.get('folders',[])]
    levels={path:architecture_html.layout(dict(level_graph(d,path,include_members=True),
                                               description=level_description(d,path)))
            for path in paths}
    nodes={k:dict(folder=d.get('node_dirs',{}).get(k,''),description=description(d,k) or
                  (level_description(d,'') if k==d.get('start') else ''),incoming=[],outgoing=[])
           for k in d['entities']}
    connections=d['relations']+(code_map.edges(d) if 'code_map' in d else [])
    for source,relation,target in connections:
        nodes[source]['outgoing'].append((relation,target))
        nodes[target]['incoming'].append((relation,source))
    labels.update(incoming=tr('上游'),outgoing=tr('下游'))
    return architecture_html.render(dict(project=d.get('project','AIL Studio'),language=language.active,
                                         labels=labels,levels=levels,nodes=nodes,
                                         width=architecture_html.CARD_WIDTH,height=architecture_html.CARD_HEIGHT))

SHAPES = {'process':'處理', 'decision':'判斷', 'terminator':'開始／結束',
          'data':'輸入／輸出', 'document':'文件'}


class Studio:
    def __init__(self,r):
        self.r=r
        base = Path(__file__).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
        self.icon=tk.PhotoImage(master=r,file=str(base/'assets'/'ail.png'))
        self.toolbar_icon=self.icon.subsample(8)
        r.iconphoto(True,self.icon,self.toolbar_icon,self.icon.subsample(16))
        r.geometry('1260x800')
        r.minsize(960,660)
        r.configure(bg=color(LINE))
        ui.configure(r)
        r.bind('<Map>',lambda e:ui.chrome(r) if e.widget is r else None,add='+')
        self.d=project(tr('未命名專案'))
        md_ids(self.d)
        self.path=None
        self.disk_revision=None
        self.source_roots={}
        self.saved=deepcopy(self.d)
        self.history=[]
        self.future=[]
        self.z=1
        self.ox=self.oy=0
        self.drag=None
        self.scope=''
        self.rendered_scope=''
        self.viewports={}
        self.description_window=None
        self.search_window=None
        self.http_window=None
        self.http_settings=http_mcp.HTTPSettings()
        self.http_service=http_mcp.HTTPService()
        self.http_transition=None
        self.http_status_seen=None
        self.closing=False
        self.sel=('node','START')
        self.inputs={}
        self.build()
        self.watch_id=self.r.after(650,self.watch_canvas)
        self.r.bind('<Destroy>',self.stop_watching,add='+')

    def stop_watching(self,event):
        if event.widget is self.r:
            self.r.after_cancel(self.watch_id)
            self.stop_http()

    def start_http_at_launch(self):
        self.http_settings=http_mcp.load()
        if self.http_settings.enabled and self.http_settings.auto_start:
            try:self.http_service.start(self.http_settings)
            except ValueError as ex:self.tip.config(text=tr(str(ex)))

    def stop_http(self):
        if self.http_transition is not None:
            self.r.after_cancel(self.http_transition)
            self.http_transition=None
        self.http_service.stop()

    def restart_http(self,settings):
        if not settings.enabled:raise ValueError('請先啟用 HTTP MCP 伺服器。')
        self.stop_http()

        def restart():
            if self.http_service.thread and self.http_service.thread.is_alive():
                self.http_transition=self.r.after(100,restart)
            else:
                self.http_transition=None
                self.http_service.start(settings)
        restart()

    def close(self):
        if self.closing or not self.leave():return
        self.closing=True
        self.stop_http()

        def finish():
            if self.http_service.thread and self.http_service.thread.is_alive():
                self.tip.config(text=tr('正在停止 HTTP MCP，完成後會關閉程式。'))
                self.r.after(100,finish)
            else:self.r.destroy()
        finish()

    def switch_language(self,persist=True):
        self.sync()
        language.active='en' if language.active=='zh-TW' else 'zh-TW'
        if persist:
            try:language.save()
            except OSError:msg.showwarning('AIL Studio',tr('無法記住語言偏好'))
        for widget in self.r.winfo_children():
            if not isinstance(widget,tk.Toplevel):widget.destroy()
        self.build()

    def build(self):
        r=self.r
        head=row(r,fill='x',pady=(0,1))
        label(head,' AIL Studio',19,INK,True,side='left',padx=12,pady=11).configure(image=self.toolbar_icon,compound='left')
        button(head,tr('＋ 新增專案'),lambda:self.open(True))
        button(head,tr('開啟'),self.open)
        self.directory_button=button(head,tr('匯入目錄 ▾'),self.directory_menu)
        button(head,tr('儲存'),self.save)
        button(head,tr('另存'),lambda:self.save(True))
        button(head,'MCP',self.mcp_settings,BG,TEAL)
        self.reload_btn=button(head,tr('同步'),self.reload_external,BG,TEAL)
        self.export_btn=button(head,tr('匯出 ▾'),self.export_menu,TEAL,WHITE,side='right',padx=12)
        button(head,'English' if language.active=='zh-TW' else '繁體中文',self.switch_language,BG,TEAL,side='right')
        self.theme_button=button(head,self.theme_label(),self.switch_theme,BG,TEAL,side='right',padx=6)
        button(head,tr('搜尋'),self.open_search,BG,TEAL,side='right')
        left=row(r,side='left',fill='y',padx=(0,1))
        left.config(width=225)
        left.pack_propagate(False)
        label(left,tr('元件庫'),16,INK,True,anchor='w',padx=16,pady=(18,2))
        label(left,tr('點擊新增或拖入畫布'),12,MUTED,anchor='w',padx=16,pady=(0,12))
        for kind,(icon,title,col) in [('Entity',types()['Entity'])]:
            tile=row(left,BG,fill='x',padx=12,pady=4)
            badge=label(tile,' '+icon+' ',15,WHITE,True,side='left',padx=8,pady=10)
            badge.config(bg=color(ui.ACTION),fg=color(ui.ON_ACTION))
            text=label(tile,title,14,INK,True,side='left')
            for w in (tile,badge,text):
                w.configure(cursor='hand2')
                w.bind('<ButtonRelease-1>',lambda e,k=kind:self.create(k,e))
        for factory in (demo,quotes):
            button(left,factory()['project'],lambda f=factory:self.change(f()),BG,TEAL,side='bottom',padx=10,pady=5,fill='x')
        self.preview_btn=button(left,tr('▶  平行預演'),self.preview,TEAL,WHITE,'top',padx=12,pady=12,fill='x')
        self.graph_hint=label(left,tr('多條出線同步分支\n多條入線等待全部'),12,MUTED,anchor='w',padx=16)
        self.graph_hint.config(justify='left')
        self.count=label(left,'',13,MUTED,True,anchor='w',padx=16,pady=(22,8))
        tools=row(left,fill='x',padx=6)
        button(tools,tr('＋ 資料夾'),self.add_folder,BG,TEAL)
        button(tools,tr('移至 ▾'),self.move_menu,BG,TEAL,side='right')
        style=ttk.Style(r)
        style.configure('AIL.Treeview',font=font(14),rowheight=26,foreground=INK)
        self.tree=ttk.Treeview(left,show='tree',selectmode='browse',style='AIL.Treeview')
        self.tree.tag_configure('folder',foreground=color(TEAL),font=font(14,True))
        scroll=ttk.Scrollbar(left,command=self.tree.yview)
        scroll.pack(side='right',fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(fill='both',expand=True,padx=6)
        self.tree.bind('<<TreeviewSelect>>',self.locate)
        self.tree.bind('<Double-Button-1>',self.open_tree_node)
        self.side=row(r,side='right',fill='y',padx=(1,0))
        self.side.config(width=315)
        self.side.pack_propagate(False)
        mid=row(r,BG,fill='both',expand=True)
        top=row(mid,fill='x',pady=(0,1))
        for t,f in [(tr('↶ 復原'),self.undo),(tr('↷ 重做'),lambda:self.undo(True))]:
            button(top,t,f)
        button(top,tr('全圖'),self.fit,side='right')
        button(top,'＋',lambda:self.zoom(1.16),side='right')
        self.percent=label(top,'100%',12,MUTED,True,side='right')
        button(top,'－',lambda:self.zoom(1/1.16),side='right')
        self.tip=label(mid,'',12,MUTED,side='bottom',fill='x',padx=12,pady=8)
        nav=row(mid,fill='x')
        button(nav,tr('全部節點'),lambda:self.navigate(None),side='right')
        self.breadcrumbs=row(nav,side='left',fill='x',expand=True)
        self.breadcrumb_scope=object()
        self.c=tk.Canvas(mid,highlightthickness=0,bg=color(BG),takefocus=True)
        self.grid_image=None
        self.c.pack(fill='both',expand=True)
        for key,fn in [('<Configure>',self.draw),('<Button-1>',self.press),
                       ('<Double-Button-1>',self.open_canvas_node),('<B1-Motion>',self.move),
                       ('<ButtonRelease-1>',self.release),('<MouseWheel>',lambda e:self.zoom(1.15 if e.delta>0 else 1/1.15,e.x,e.y)),
                       ('<Delete>',lambda e:self.remove()),('<Escape>',lambda e:self.cancel())]:
            self.c.bind(key,fn)
        r.bind('<Control-s>',lambda e:self.save())
        r.bind('<Control-n>',lambda e:self.open(True))
        r.bind('<Control-o>',lambda e:self.open())
        r.bind('<Control-k>',self.open_search)
        self.c.bind('<Control-z>',lambda e:self.undo())
        self.c.bind('<Control-y>',lambda e:self.undo(True))
        r.protocol('WM_DELETE_WINDOW',self.close)
        self.refresh()

    def theme_label(self):
        return tr('切換至亮色' if ui.name=='dark' else '切換至深色')

    def switch_theme(self,persist=True):
        previous=ui.name
        ui.name='dark' if previous=='light' else 'light'
        ui.configure(self.r)
        ui.repaint(self.r,previous)
        self.tree.tag_configure('folder',foreground=color(TEAL))
        self.theme_button.config(text=self.theme_label())
        self.draw()
        if persist:
            try:ui.save()
            except OSError:self.tip.config(text=tr('無法記住外觀偏好'))

    def mcp_settings(self):
        win=ui.window(self.r)
        win.title('AIL Studio · MCP')
        win.transient(self.r)
        executable=Path(sys.executable).as_posix()
        args=['--mcp'] if getattr(sys,'frozen',False) else [Path(__file__).with_name('ail_mcp.py').resolve().as_posix()]
        config={'command':executable,'args':args}
        data=json.dumps({'mcpServers':{'ail-studio':config}},ensure_ascii=False,indent=2)
        toml='[mcp_servers.ail-studio]\ncommand = '+json.dumps(executable,ensure_ascii=False)+'\nargs = '+json.dumps(args,ensure_ascii=False)+'\nstartup_timeout_sec = 30'
        label(win,tr('讓 AI 讀寫 AIL 專案'),19,INK,True,padx=20,pady=16,anchor='w')
        label(win,tr('複製設定到 AI 用戶端並重新連線。預設可讀寫專案目錄。'),14,MUTED,padx=20,anchor='w').config(wraplength=500,justify='left')
        box=tk.Text(win,height=10,width=64,wrap='char',font=('Consolas',-15),bg=color(BG),fg=color(INK),relief='flat',padx=10,pady=10)
        box.pack(fill='both',expand=True,padx=20,pady=12)
        box.insert('1.0',data)
        box.config(state='disabled')
        bar=row(win,fill='x',padx=20,pady=12)
        status=label(bar,'',13,TEAL,side='right')
        def copy(value):
            box.config(state='normal')
            box.delete('1.0','end')
            box.insert('1.0',value)
            box.config(state='disabled')
            win.clipboard_clear()
            win.clipboard_append(value)
            status.config(text=tr('已複製'))
        button(bar,tr('複製 JSON'),lambda:copy(data),TEAL,WHITE)
        button(bar,tr('複製 Codex 設定'),lambda:copy(toml),BG,TEAL,padx=6)
        button(bar,tr('HTTP MCP 設定'),self.open_http_settings,BG,TEAL,padx=6)
        share=tk.BooleanVar(win,False)
        source=tk.StringVar(win,'')
        def toggle():
            nonlocal data,toml
            updated=args+(['--canvas',path] if share.get() else [])
            if source.get():updated+=['--source',source.get()]
            config['args']=updated
            data=json.dumps({'mcpServers':{'ail-studio':config}},ensure_ascii=False,indent=2)
            toml=toml.split('\nargs = ')[0]+'\nargs = '+json.dumps(updated,ensure_ascii=False)+'\nstartup_timeout_sec = 30'
            box.config(state='normal')
            box.delete('1.0','end')
            box.insert('1.0',data)
            box.config(state='disabled')
            status.config(text='')
        def choose_source():
            if source.get():
                source.set('')
            else:
                source.set(fd.askdirectory(parent=win,mustexist=True,title=tr('選擇程式專案目錄')))
            pick.config(text=tr('取消原始碼目錄') if source.get() else tr('允許 AI 分析指定原始碼目錄'))
            toggle()
        pick=button(win,tr('允許 AI 分析指定原始碼目錄'),choose_source,BG,TEAL,'top',pady=6)
        if self.path:
            path=Path(self.path).resolve().as_posix()
            ttk.Checkbutton(win,text=tr('另允許 AI 讀寫目前畫布')+' · '+path,variable=share,
                           command=toggle).pack(anchor='w',padx=16,pady=8)

    def open_http_settings(self):
        if self.closing:return
        from http_mcp_ui import open_settings
        open_settings(self)

    def local_changes(self):
        if self.d!=self.saved:return True
        if not self.inputs:return False
        if 'level_description' in self.inputs:
            return self.inputs['level_description'].get('1.0','end-1c')!=level_description(self.d,self.inspected_level())
        kind,k=self.sel
        values={name:w.get('1.0','end-1c') for name,w in self.inputs.items()}
        if kind=='edge':return values['name']!=self.d['relations'][k][1]
        return values['title']!=k or values['description']!=description(self.d,k)

    def watch_canvas(self):
        try:
            status=self.http_service.status
            if status!=self.http_status_seen:
                self.http_status_seen=status
                if status[1]:
                    title,detail=status[1]
                    self.tip.config(text=tr(title)+'  '+detail)
            if self.path and not self.drag and not self.r.grab_current():
                self.sync_external()
        except (ValueError,OSError,KeyError,TypeError,AttributeError,tk.TclError) as ex:
            self.tip.config(text=tr('同步暫停')+' · '+str(ex))
        finally:self.watch_id=self.r.after(650,self.watch_canvas)

    def reload_external(self):
        if not self.path:
            self.tip.config(text=tr('請先開啟或儲存畫布'))
            return
        try:self.sync_external(True)
        except Exception as ex:msg.showerror('AIL Studio',str(ex))

    def sync_external(self,manual=False):
        raw=Path(self.path).read_bytes()
        revision=live.revision(raw)
        if revision==self.disk_revision:
            if manual:self.tip.config(text=tr('畫布已是最新版本'))
            if self.reload_btn['text']!=tr('同步'):self.reload_btn.config(text=tr('同步'))
            return
        incoming=validate(json.loads(raw))
        ids=md_ids(incoming)
        if self.local_changes():
            self.reload_btn.config(text=tr('同步衝突'))
            self.tip.config(text=tr('外部版本已更新。請另存本機副本，或按「同步衝突」載入新版。'))
            if not manual or not msg.askyesno('AIL Studio',tr('捨棄尚未儲存的本機修改，載入磁碟版本？'),default='no'):return
        selected=None
        if self.sel and self.sel[0]=='node':
            old=self.sel[1]
            ident=self.d['file_ids'].get(old)
            selected=next((k for k,v in ids.items() if v==ident),old if old in ids else None)
            selected=('node',selected) if selected else None
        elif self.sel and self.sel[0]=='folder':
            path=self.sel[1]
            if not path or path in incoming.get('folders',[]):selected=self.sel
        if self.d!=incoming:self.mark()
        previous=(self.scope,self.cards)
        self.d=incoming
        self.saved=deepcopy(incoming)
        self.disk_revision=revision
        self.sel=selected
        self.refresh()
        if previous!=(self.scope,self.cards) or any(not (0<=self.pos(k)[0]<=self.c.winfo_width()-W*self.z and
                    0<=self.pos(k)[1]<=self.c.winfo_height()-H*self.z) for k in self.visible):
            self.fit()
        self.reload_btn.config(text=tr('同步'))
        self.tip.config(text=tr('已同步外部變更'))

    def preview(self):
        if 'code_map' in self.d:
            self.import_source(True)
            return
        self.apply()
        try:deps=dependencies(self.d)
        except ValueError as ex:return msg.showwarning(tr('流程檢查'),str(ex))
        win=ui.window(self.r)
        win.title(tr('平行預演'))
        win.geometry('570x430')
        label(win,tr('平行預演'),19,TEAL,True,anchor='w',padx=20,pady=14)
        label(win,tr('每個節點模擬 0.8 秒，最多同時 8 個。僅預演相依關係。'),13,MUTED,anchor='w',padx=20)
        status=label(win,tr('準備中'),14,TEAL,True,anchor='w',padx=20,pady=12)
        log=tk.Listbox(win,font=font(14),bg=color(BG),fg=color(INK),bd=0,highlightthickness=0)
        log.pack(fill='both',expand=True,padx=20,pady=14)
        events=Queue()
        start=monotonic()
        marker=self.d.get('start')
        def simulate(k):
            events.put((monotonic()-start,k,True))
            if k!=marker:sleep(.8)
            events.put((monotonic()-start,k,False))
        def worker():
            try:run_parallel(deps,simulate)
            finally:events.put(None)
        running=set()
        def poll():
            try:
                while True:
                    item=events.get_nowait()
                    if item is None:
                        status.config(text=tr('預演結束'))
                        return
                    elapsed,k,started=item
                    state=tr('開始') if started else tr('完成')
                    (running.add if started else running.discard)(k)
                    status.config(text=tr('執行中')+f'  {len(running)}   '+ tr('、').join(sorted(running))[:32])
                    log.insert('end',f'  {elapsed:6.2f} s     {state}     {k}')
                    log.see('end')
            except Empty:win.after(45,poll)
        Thread(target=worker,daemon=True).start()
        poll()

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
            self.fit()

    def sync(self):
        if not self.inputs:return
        vals={k:w.get('1.0','end-1c') for k,w in self.inputs.items()}
        if 'level_description' in vals:
            path=self.inspected_level()
            value=vals['level_description']
            if value!=level_description(self.d,path):
                self.mark()
                if path:
                    descriptions=self.d.setdefault('folder_descriptions',{})
                    if value:descriptions[path]=value
                    else:descriptions.pop(path,None)
                else:self.d['summary']=value
            return
        typ,k=self.sel
        if typ=='node':
            title=vals['title'].strip()
            desc=vals['description']
            if title==k and desc==description(self.d,k):return
            self.mark()
            try:self.sel=('node',edit(self.d,k,title,desc))
            except ValueError as ex:
                msg.showwarning(tr('保留原標題'),str(ex))
                edit(self.d,k,k,desc)
                self.inputs['title'].delete('1.0','end')
                self.inputs['title'].insert('1.0',k)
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
        if self.scope and self.scope not in self.d.get('folders',[]):self.scope=''
        if self.scope is not None and self.sel and self.sel[0]=='node':
            self.scope=self.d.get('node_dirs',{}).get(self.sel[1],'')
        changed_scope=self.scope!=self.rendered_scope
        if changed_scope:
            self.viewports[self.rendered_scope]=(self.z,self.ox,self.oy)
            self.rendered_scope=self.scope
        self.prepare_level()
        if self.sel and self.sel[0]=='trace' and self.sel[1] not in self.trace_links:self.sel=None
        if self.sel and self.sel[0]=='folder' and self.sel[1] and self.sel[1] not in self.d.get('folders',[]):
            self.sel=None
        self.inputs={}
        for w in self.side.winfo_children():w.destroy()
        p=self.side
        name=self.d.get('project',tr('舊版專案'))
        self.r.title(name+'   •   AIL Studio')
        architecture='code_map' in self.d
        self.preview_btn.config(text=tr('更新程式架構') if architecture else tr('▶  平行預演'))
        self.graph_hint.config(text=tr('虛線指向被引用的模組\n實線為人工關係') if architecture else tr('多條出線同步分支\n多條入線等待全部'))
        self.count.config(text=tr('節點 ')+str(len(self.d['entities']))+'   /   '+tr('連線 ')+str(len(self.d['relations'])+(len(code_map.edges(self.d)) if architecture else 0)))
        self.render_tree()
        self.tip.config(text=tr('拖曳空白處平移   ·   滾輪縮放   ·   從右側圓點拖到目標建立連線'))
        if self.overview_routes:
            self.tip.config(text=tr('點選連線追蹤來源與目標   ·   拖曳空白處平移   ·   滾輪縮放'))
        trace=self.sel and self.sel[0]=='trace'
        layer=(self.sel is None and self.scope is not None) or (
            self.sel and (self.sel[0]=='folder' or
                          self.sel==('node',self.d.get('start')) and self.scope==''))
        heading='連線追蹤' if trace else '層級說明' if layer else '屬性'
        label(p,tr(heading),16,INK,True,anchor='w',padx=16,pady=16)
        if layer:
            path=self.inspected_level()
            label(p,path or tr('總覽'),16,TEAL,True,anchor='w',padx=16).configure(wraplength=275,justify='left')
            if self.sel and self.sel[0]=='folder' and path!=self.scope:
                label(p,tr('連點兩下資料夾可進入該層。'),13,MUTED,anchor='w',padx=16,pady=(8,0))
            self.field('level_description',tr('說明'),level_description(self.d,path),9)
            button(p,tr('套用變更'),self.apply,TEAL,WHITE,'top',fill='x',padx=16,pady=12)
            if self.sel==('node',self.d.get('start')):
                button(p,tr('節點文件'),lambda:self.split(True),BG,TEAL,'top',fill='x',padx=16)
        elif self.sel:
            typ,k=self.sel
            if typ=='node':
                label(p,k[:24],16,TEAL,True,anchor='w',padx=16)
                button(p,tr('節點文件'),lambda:self.split(True),BG,TEAL,'top',fill='x',padx=16,pady=4)
                if k!=self.d.get('start'):
                    bar=row(p,fill='x',padx=16)
                    label(bar,tr('形狀'),12,MUTED,side='left',padx=(0,8))
                    options={tr(title):shape for shape,title in SHAPES.items()}
                    selected=self.d.get('shapes',{}).get(k,'process')
                    picker=ttk.Combobox(bar,state='readonly',values=list(options),width=14)
                    picker.set(tr(SHAPES.get(selected,SHAPES['process'])))
                    picker.pack(side='left')
                    picker.bind('<<ComboboxSelected>>',lambda e:self.set_shape(options[picker.get()]))
                    facts=code_map.node_facts(self.d,k)
                    if facts:
                        pane=Reader(p,compact=True)
                        pane.text.configure(height=4)
                        pane.pack(fill='x',padx=8)
                        pane.render(facts)
                    self.field('title',tr('標題'),k,1)
                    self.blocks=BlockEditor(p,description(self.d,k),compact=True)
                    self.inputs['description']=self.blocks.text
            elif typ=='edge':
                a,r,b=self.d['relations'][k]
                self.endpoint_button(p,tr('來源'),a)
                self.endpoint_button(p,tr('目標'),b)
                self.field('name',tr('關係名稱   Relation'),r,2)
            else:
                self.render_trace(p,k)
        if self.inputs and not layer:
            if 'description' in self.inputs:
                actions=row(p,side='bottom',fill='x',padx=12,pady=10)
                button(actions,tr('套用變更'),self.apply,TEAL,WHITE)
                button(actions,tr('刪除節點'),self.remove,WHITE,ui.DANGER,'right')
                bar=row(p,fill='x',padx=12,pady=(12,4))
                button(bar,tr('＋ 區塊'),self.blocks.menu,BG,TEAL)
                button(bar,'B',lambda:self.blocks.inline('**'),WHITE,INK)
                button(bar,tr('展開'),self.read_description,BG,TEAL,'right')
                self.blocks.pack(fill='both',expand=True,padx=6)
            else:
                button(p,tr('套用變更'),self.apply,TEAL,WHITE,'top',fill='x',padx=16,pady=12)
                button(p,tr('刪除連線'),self.remove,WHITE,ui.DANGER,'top',fill='x',padx=16)
        elif not trace and not layer:
            if self.d.get('summary'):
                label(p,self.d['project'],15,TEAL,True,anchor='w',padx=16,pady=6)
                label(p,self.d['summary'],14,INK,anchor='w',padx=16,pady=8).config(wraplength=214,justify='left')
            label(p,tr('從左側加入實體，接著從\nSTART 右側的圓點拉出連線。\n\n點選線上的名稱可編輯關係。'),13,MUTED,anchor='w',padx=16,pady=16).config(justify='left')
        for field in self.inputs.values():
            field.bind('<Control-k>',self.open_search)
        if changed_scope:
            viewport=self.viewports.get(self.scope)
            if viewport is None:self.fit()
            else:
                self.z,self.ox,self.oy=viewport
                self.draw()
        else:self.draw()
        self.refresh_description()

    def inspected_level(self):
        if self.sel and self.sel[0]=='folder':return self.sel[1]
        return self.scope or ''

    def endpoint_button(self,parent,role,key):
        control=button(parent,role+'  ›  '+key,lambda:self.locate_node(key),BG,TEAL,
                       'top',fill='x',padx=16,pady=(0,4))
        control.configure(anchor='w',wraplength=260,justify='left')

    def render_trace(self,parent,key):
        source,target,kind=key
        def title(endpoint):
            typ,_,name=endpoint.partition(':')
            return name.rsplit('/',1)[-1] if typ=='folder' else name
        label(parent,title(source)+'  →  '+title(target),16,INK,True,padx=16,anchor='w').configure(
            wraplength=270,justify='left')
        members=self.trace_links[key]
        category=tr('程式引用' if kind=='import' else '人工關係')
        label(parent,category+'  ·  '+str(len(members)),13,MUTED,padx=16,pady=(5,8),anchor='w')
        label(parent,tr('點選來源或目標可跳至節點。'),12,MUTED,padx=16,pady=(0,10),anchor='w')
        panel=row(parent,fill='both',expand=True,padx=14,pady=(0,14))
        tree=ttk.Treeview(panel,show='tree',style='AIL.Treeview',selectmode='browse')
        tree.column('#0',width=252)
        scroll=ttk.Scrollbar(panel,command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        tree.pack(side='left',fill='both',expand=True)
        targets={}
        for a,relation,b in members:
            branch=tree.insert('','end',text=relation,open=True)
            for role,node in [(tr('來源'),a),(tr('目標'),b)]:
                targets[tree.insert(branch,'end',text=role+'  ›  '+node)]=node
        def jump(event):
            item=tree.identify_row(event.y) if event.type==tk.EventType.ButtonRelease else tree.focus()
            if item in targets:
                self.locate_node(targets[item])
                return 'break'
        tree.bind('<ButtonRelease-1>',jump)
        tree.bind('<Return>',jump)

    def set_shape(self,shape):
        self.sync()
        key=self.sel[1]
        if self.d.get('shapes',{}).get(key,'process')!=shape:
            self.mark()
            self.d.setdefault('shapes',{})[key]=shape
        self.refresh()

    def field(self,key,title,value,h):
        label(self.side,title,13,MUTED,True,anchor='w',padx=16,pady=(13,5))
        w=tk.Text(self.side,height=h,width=15,font=font(14),relief='flat',bg=color(BG),fg=color(INK),
                  padx=8,pady=6,highlightthickness=1,insertbackground=color(INK),selectbackground=color(ui.SELECTION),selectforeground=color(INK),highlightbackground=color(LINE),highlightcolor=color(TEAL),wrap='word',undo=True)
        w.pack(fill='x',padx=16)
        w.insert('1.0',value)
        self.inputs[key]=w

    def navigate(self,path):
        self.sync()
        self.sel=None
        self.scope=path
        self.refresh()

    def render_breadcrumbs(self):
        if self.breadcrumb_scope==self.scope:return
        self.breadcrumb_scope=self.scope
        for widget in self.breadcrumbs.winfo_children():widget.destroy()
        paths=[('',tr('總覽'))]
        if self.scope is None:paths.append((None,tr('全部節點')))
        elif self.scope:
            parts=self.scope.split('/')
            paths.extend(('/'.join(parts[:i+1]),name) for i,name in enumerate(parts))
        self.breadcrumb_buttons={}
        hidden=paths[1:-2] if len(paths)>4 else []
        for i,(path,name) in enumerate(paths[:1]+paths[1+len(hidden):]):
            if i:
                label(self.breadcrumbs,'›',14,MUTED,side='left')
            if i==1 and hidden:
                def more():
                    menu=ui.Menu(overflow)
                    for destination,_ in hidden:
                        menu.add_command(label=destination,command=lambda p=destination:self.navigate(p))
                    menu.tk_popup(overflow.winfo_rootx(),overflow.winfo_rooty()+overflow.winfo_height())
                overflow=button(self.breadcrumbs,'…',more,fg=TEAL)
                label(self.breadcrumbs,'›',14,MUTED,side='left')
            short=name[:10]+'…' if len(name)>10 else name
            if path==self.scope:
                label(self.breadcrumbs,short,13,INK,True,side='left',padx=8)
            else:
                self.breadcrumb_buttons[path]=button(self.breadcrumbs,short,
                                                      lambda path=path:self.navigate(path),fg=TEAL)

    def prepare_level(self):
        self.render_breadcrumbs()
        self.cards={}
        self.links=[]
        self.trace_links={}
        self.overview_positions={}
        self.overview_routes=[]
        if self.scope is None:
            self.visible=self.d['entities']
            return
        view=level_graph(self.d,self.scope,include_members=True)
        self.visible=dict.fromkeys(view['nodes'])
        self.links=view['edges']
        self.trace_links={(edge['source'],edge['target'],edge['kind']):edge['members']
                          for edge in self.links}
        if self.scope=='' and view['folders']:
            nodes=['node:'+k for k in self.visible]
            folders=['folder:'+item['path'] for item in view['folders']]
            edges=[(a,b,kind,('trace',(a,b,kind))) for a,b,kind in self.trace_links
                   if a.startswith('folder:') or b.startswith('folder:') or kind=='import']
            edges.extend(('node:'+a,'node:'+b,'relation',('edge',i))
                         for i,(a,_,b) in enumerate(self.d['relations']) if a in self.visible and b in self.visible)
            positions,routes=arrange(nodes+folders,[(a,b) for a,b,_,_ in edges],W,H)
            self.overview_positions={k:positions['node:'+k] for k in self.visible}
            self.cards={item['path']:(*positions['folder:'+item['path']],item['count'])
                        for item in view['folders']}
            self.overview_routes=[(route,kind,selection) for route,(_,_,kind,selection) in zip(routes,edges)]
            self.links=[]
            return
        positions=[self.d['entities'][k][:2] for k in self.visible]
        left=min((x for x,y in positions),default=0)
        top=min((y for x,y in positions),default=0)
        cols=max(2,int(len(view['folders'])**.5+.99))
        rows=(len(view['folders'])+cols-1)//cols
        for i,item in enumerate(view['folders']):
            self.cards[item['path']]=(left+i%cols*300,top-(rows-i//cols)*170,item['count'])

    def pos(self,k):
        x,y=self.overview_positions.get(k,self.d['entities'][k][:2])
        return self.ox+x*self.z,self.oy+y*self.z

    def output_ports(self,k):
        x,y=self.pos(k)
        w,h=W*self.z,H*self.z
        if self.d.get('shapes',{}).get(k)=='decision' and k!=self.d.get('start'):
            return {'yes':(x+w,y+h/2), 'no':(x+w/2,y+h)}
        return {None:(x+w,y+h/2)}

    def draw(self,event=None):
        c,z=self.c,self.z
        c.delete('all')
        self.edges={}
        self.percent.config(text=f'{z:.0%}')
        step=max(20,round(26*z))
        size=(c.winfo_width()+step,c.winfo_height()+step)
        grid_key=(size,step,ui.name)
        if self.grid_image is None or self.grid_key!=grid_key:
            tile=tk.PhotoImage(master=c,width=step,height=step)
            tile.put(color(BG),to=(0,0,step,step))
            tile.put(color(ui.GRID),to=(0,0,2,2))
            self.grid_image=tk.PhotoImage(master=c,width=size[0],height=size[1])
            c.tk.call(str(self.grid_image),'copy',str(tile),'-to',0,0,*size)
            self.grid_key=grid_key
        c.create_image(int(self.ox)%step-step,int(self.oy)%step-step,image=self.grid_image,anchor='nw')
        w,h=W*z,H*z
        badges=[]
        for route,kind,selection in self.overview_routes:
            points=[coordinate for x,y in route for coordinate in (self.ox+x*z,self.oy+y*z)]
            active=self.sel==selection
            line=c.create_line(*points,width=3 if active else 2,fill=color(TEAL if active else ui.EDGE),
                               arrow='last',dash=(5,3) if kind=='import' else ())
            self.edges[line]=selection
            if selection[0]=='trace':
                count=len(self.trace_links[selection[1]])
                if count>1 or active:
                    (a,b),(u,v)=max(zip(route,route[1:]),key=lambda pair:
                                    abs(pair[0][0]-pair[1][0])+abs(pair[0][1]-pair[1][1]))
                    badges.append((self.ox+(a+u)*z/2,self.oy+(b+v)*z/2,count,selection))
        for tx,ty,count,selection in badges:
            dot=c.create_oval(tx-10,ty-10,tx+10,ty+10,fill=color(WHITE),outline=color(LINE))
            text=c.create_text(tx,ty,text=str(count),fill=color(TEAL),font=font(11,True))
            self.edges[dot]=self.edges[text]=selection
        def center(key):
            kind,_,name=key.partition(':')
            if kind=='node':x,y=self.pos(name)
            else:
                u,v,_=self.cards[name]
                x,y=self.ox+u*z,self.oy+v*z
            return x+w/2,y+h/2
        for edge in self.links:
            a,b=edge['source'],edge['target']
            if not (a.startswith('folder:') or b.startswith('folder:')):continue
            x,y=center(a)
            u,v=center(b)
            dx,dy=u-x,v-y
            scale=max(abs(dx)/w,abs(dy)/h)
            if scale<=1:continue
            selection=('trace',(a,b,edge['kind']))
            active=self.sel==selection
            line=c.create_line(x,y,u-dx/(2*scale),v-dy/(2*scale),arrow='last',
                               width=3 if active else 2,fill=color(TEAL if active else ui.EDGE),
                               dash=(5,3) if edge['kind']=='import' else ())
            self.edges[line]=selection
        for path,(u,v,n) in self.cards.items():
            x,y=self.ox+u*z,self.oy+v*z
            active=self.sel==('folder',path)
            c.create_rectangle(x,y,x+w,y+h,fill=color(ui.GROUP),outline=color(TEAL if active else LINE),width=2)
            name=path.split('/')[-1]
            c.create_text(x+16*z,y+34*z,text=name[:10]+('…' if len(name)>10 else ''),
                          anchor='w',font=font(16*z,True),fill=color(INK))
            c.create_text(x+16*z,y+74*z,text=tr('節點 ')+str(n)+'   ›',anchor='w',font=font(14*z,True),fill=color(TEAL))
        outgoing=Counter(a for a,b in set((a,b) for a,_,b in self.d['relations']))
        incoming=Counter(b for a,b in set((a,b) for a,_,b in self.d['relations']))
        architecture='code_map' in self.d
        derived=code_map.edges(self.d) if architecture else []
        selected=self.sel[1] if self.sel and self.sel[0]=='node' else None
        if selected in {k for a,_,b in derived for k in (a,b)}:
            derived=[e for e in derived if selected in (e[0],e[2])]
        for i,(a,r,b) in enumerate(self.d['relations']+derived):
            if self.overview_positions or (self.scope=='' and self.cards):break
            if a not in self.visible or b not in self.visible:continue
            x,y=self.pos(a)
            u,v=self.pos(b)
            x+=w;y+=h/2;v+=h/2
            col=color(TEAL if self.sel==('edge',i) else ui.EDGE)
            m=(x+u)/2;l=(y+v)/2
            if u-x>55*z:
                pts=[x,y,m,y,m,v,u,v]
            else:
                l=(y+v)/2 if abs(y-v)>h+40*z else max(y,v)+h*.87
                pts=[x,y,x+26*z,y,x+26*z,l,u-26*z,l,u-26*z,v,u,v]
            if i<len(self.d['relations']) and r.strip().casefold() in ('否','no'):
                port=self.output_ports(a).get('no')
                if port:
                    x,y=port
                    l=max(y+26*z,(y+v)/2)
                    # When the target sits beside the diamond, leave room to turn
                    # under both nodes before approaching the target from the left.
                    m=u-30*z
                    if m<x and v<=y:l=max(l,v+h/2+26*z)
                    pts=[x,y,x,l,m,l,m,v,u,v]
                    m=(x+m)/2
            if i>=len(self.d['relations']):
                focus=self.sel in [('node',a),('node',b)]
                lane=(32+9*(i%6))*z
                gap=u-x+w
                if abs(gap)<w:
                    pts=[x,y,x+lane,y,x+lane,v,u+w,v]
                else:
                    direction=1 if gap>0 else -1
                    left,right=(x,u) if gap>0 else (x-w,u+w)
                    start=left+direction*lane
                    end=right-direction*(105*z-lane)
                    if abs(gap)<2*w:
                        pts=[left,y,start,y,start,v,right,v]
                    else:
                        row_y=y+(1 if v>=y else -1)*(H/2+15+7*(i%5))*z
                        pts=[left,y,start,y,start,row_y,end,row_y,end,v,right,v]
                identity=('node:'+a,'node:'+b,'import')
                active=self.sel==('trace',identity)
                line=c.create_line(*pts,width=3 if active else 2 if focus else 1.5,
                              fill=color(TEAL if active else (TEAL if a==selected else ui.BLUE) if focus else ui.EDGE),
                              dash=(6,3),arrow='last',arrowshape=(9,11,4))
                if identity in self.trace_links:self.edges[line]=('trace',identity)
                continue
            line=c.create_line(*pts,width=2,fill=col,arrow='last',arrowshape=(10,12,5))
            text=c.create_text(m,l,text=r[:16],font=font(13*z,True),fill=col)
            left,top,right,bottom=c.bbox(text)
            back=c.create_rectangle(left-5,top-3,right+5,bottom+3,fill=color(WHITE),outline=color(LINE))
            c.tag_raise(text)
            for part in (line,text,back):self.edges[part]=('edge',i)
        modules={title:self.d['code_map']['files'][path] for path,title in code_map.mapped(self.d).items()} if architecture else {}
        for k in self.visible:
            _,_,fields,rules=self.d['entities'][k]
            x,y=self.pos(k)
            if x+w<-15 or y+h<0 or x>c.winfo_width()+15 or y>c.winfo_height():continue
            start=k==self.d.get('start')
            active=self.sel==('node',k)
            shape='terminator' if start else self.d.get('shapes',{}).get(k,'process')
            node_ink=color(ui.ON_ACTION if start else ui.BLUE)
            def box(dx,dy,fill,outline):
                X,Y=x+dx,y+dy
                if shape=='decision':
                    c.create_polygon(X+w/2,Y,X+w,Y+h/2,X+w/2,Y+h,X,Y+h/2,
                                     fill=fill,outline=outline,width=2)
                    return
                if shape=='terminator':
                    c.create_oval(X,Y,X+w,Y+h,fill=fill,outline=outline,width=2)
                    return
                if shape=='data':
                    slant=18*z
                    c.create_polygon(X+slant,Y,X+w,Y,X+w-slant,Y+h,X,Y+h,
                                     fill=fill,outline=outline,width=2)
                    return
                if shape=='document':
                    c.create_polygon(X,Y,X+w,Y,X+w,Y+h-10*z,X+w*.74,Y+h-18*z,
                                     X+w*.43,Y+h,X,Y+h-5*z,fill=fill,outline=outline,width=2)
                    return
                rad=14*z
                c.create_polygon(X+rad,Y,X+w-rad,Y,X+w,Y,X+w,Y+rad,X+w,Y+h-rad,X+w,Y+h,X+w-rad,Y+h,
                                 X+rad,Y+h,X,Y+h,X,Y+h-rad,X,Y+rad,X,Y,smooth=True,fill=fill,outline=outline,width=2)
            box(1,3,color(ui.SHADOW),color(ui.SHADOW))
            box(0,0,color(ui.START if start else WHITE),color(TEAL if active else LINE))
            def txt(a,b,t,f,size,bold=False):
                centered=shape in ('decision','terminator')
                c.create_text(x+w/2 if centered else x+a*z,y+b*z,text=t,
                              anchor='center' if centered else 'w',font=font(size*z,bold),fill=f)
            badges=(['START'] if start else [])+([tr('等全部')] if incoming[k]>1 else [])+([tr('平行 ')+str(outgoing[k])] if outgoing[k]>1 else [])
            if architecture:
                badges=['架構索引' if start else '已移除' if modules.get(k,{}).get('missing') else self.d.get('node_dirs',{}).get(k,'模組')]
            if shape!='decision':txt(28 if shape=='data' else 16,21,'  /  '.join(badges) or tr('實體'),node_ink,12,True)
            txt(28 if shape=='data' else 16,52 if shape=='decision' else 49,k[:10 if shape=='decision' else 15],color(ui.ON_ACTION if start else INK),17,True)
            desc=self.d['project'] if start else description(self.d,k).strip() or tr('點選編輯敘述')
            if k in modules:
                info=modules[k]
                desc=f"{len(info['symbols'])} 介面 · {len(info['refs'])} 引用"
            snippet=re.sub(r'^#{1,6}\s+','',desc.splitlines()[0])
            if shape not in ('decision','document'):
                txt(28 if shape=='data' else 16,77,snippet[:12],color(ui.ON_ACTION if start else MUTED),13)
            cy=y+h/2
            if not start:c.create_oval(x-5,cy-5,x+5,cy+5,fill=color(WHITE),outline=color(ui.EDGE),width=2)
            for branch,(px,py) in self.output_ports(k).items():
                c.create_oval(px-7,py-7,px+7,py+7,fill=color(TEAL),outline=color(WHITE),width=2)
                if branch:
                    is_yes=branch=='yes'
                    c.create_text(px-19*z if is_yes else px+13*z,
                                  py-15*z if is_yes else py+10*z,
                                  text=tr('是' if is_yes else '否'),fill=color(TEAL),
                                  anchor='e' if is_yes else 'w',font=font(12*z,True))
        if self.drag and self.drag[0]=='wire':
            _,a,branch,u,v=self.drag
            x,y=self.output_ports(a)[branch]
            c.create_line(x,y,u,v,fill=color(TEAL),width=2,dash=(6,3),arrow='last')

    def hit(self,e):
        for k in reversed(self.visible):
            x,y=self.pos(k)
            if x-11<=e.x<=x+W*self.z+11 and y<=e.y<=y+H*self.z:
                return k
        return None

    def open_canvas_node(self,event):
        path=self.folder_at(event.x,event.y)
        if path is not None and self.sel==('folder',path):
            self.navigate(path)
            return 'break'
        key=self.hit(event)
        if key is None or self.sel!=('node',key):return
        if any(abs(event.x-x)<14 and abs(event.y-y)<14 for x,y in self.output_ports(key).values()):
            return
        self.read_description()
        return 'break'

    def folder_at(self,x,y):
        for path,(u,v,_) in self.cards.items():
            left,top=self.ox+u*self.z,self.oy+v*self.z
            if left<=x<=left+W*self.z and top<=y<=top+H*self.z:return path

    def inspect_folder(self,path):
        if self.sel==('folder',path):return
        self.sync()
        self.sel=('folder',path)
        self.refresh()

    def connection_at(self,x,y):
        def distance(item):
            if self.c.type(item)!='line':
                left,top,right,bottom=self.c.bbox(item)
                return max(left-x,0,x-right)**2+max(top-y,0,y-bottom)**2
            coords=self.c.coords(item)
            nearest=float('inf')
            for i in range(0,len(coords)-2,2):
                a,b,u,v=coords[i:i+4]
                dx,dy=u-a,v-b
                length=dx*dx+dy*dy
                t=max(0,min(1,((x-a)*dx+(y-b)*dy)/length)) if length else 0
                nearest=min(nearest,(x-a-t*dx)**2+(y-b-t*dy)**2)
            return nearest

        candidates=[item for item in reversed(self.c.find_overlapping(x-5,y-5,x+5,y+5))
                    if item in self.edges]
        if candidates:return self.edges[min(candidates,key=distance)]

    def press(self,e):
        self.sync()
        self.c.focus_set()
        for k in reversed(self.visible):
            for branch,(x,y) in self.output_ports(k).items():
                if abs(e.x-x)<14 and abs(e.y-y)<14:
                    self.sel=('node',k)
                    self.refresh()
                    self.drag=('wire',k,branch,e.x,e.y)
                    self.tip.config(text=tr('拖到另一張卡片，放開以連接'))
                    return
        path=self.folder_at(e.x,e.y)
        if path is not None:
            self.inspect_folder(path)
            return
        k=self.hit(e)
        if k:
            self.sel=('node',k)
            self.refresh()
            x,y=self.pos(k)
            if k not in self.overview_positions:self.drag=('node',k,e.x-x,e.y-y,False)
            return
        connection=self.connection_at(e.x,e.y)
        if connection:
            self.sel=connection
            self.refresh()
            return
        self.sel=None
        self.refresh()
        self.drag=('pan',e.x-self.ox,e.y-self.oy)

    def move(self,e):
        if not self.drag:return
        if self.drag[0]=='wire':self.drag=(*self.drag[:3],e.x,e.y)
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
            _,a,branch,_,_=self.drag
            b=self.hit(e)
            if b and a!=b and b!=self.d.get('start'):
                self.mark()
                name=tr({'yes':'是','no':'否'}[branch]) if branch else None
                self.sel=('edge',link(self.d,a,b,name))
                self.refresh()
                w=self.inputs['name']
                w.focus_set()
                w.tag_add('sel','1.0','end-1c')
                self.tip.config(text=tr('已連接，請在右側輸入關係名稱'))
            else:self.tip.config(text=tr('取消連線。請拖到其他一般節點。'))
        self.cancel()

    def world(self,x,y):
        return [min(5000,max(0,round(v/self.z))) for v in (x-self.ox,y-self.oy)]

    def create(self,kind,e):
        dest=self.current_folder()
        self.sync()
        x=e.x_root-self.c.winfo_rootx();y=e.y_root-self.c.winfo_rooty()
        if 0<=x<self.c.winfo_width() and 0<=y<self.c.winfo_height():
            xy=self.world(x-W*self.z/2,y-H*self.z/2)
        else:
            # Try vacant grid positions before reusing any canvas space.
            slots=([65+310*col,150+185*line] for line in range(27) for col in range(3))
            xy=next((pos for pos in slots if all(abs(pos[0]-v[0])>W+20 or abs(pos[1]-v[1])>H+20
                                                for v in self.d['entities'].values())),None)
            if xy is None:
                xy=self.world(self.c.winfo_width()/2,self.c.winfo_height()/2)
        k=next_title(self.d)
        self.mark()
        self.d['entities'][k]=xy+['','']
        if dest:self.d.setdefault('node_dirs',{})[k]=dest
        md_ids(self.d)
        self.d.setdefault('kinds',{})[k]=kind
        self.sel=('node',k)
        self.refresh()
        self.tip.config(text=tr('已新增 ')+k+tr('   ·   可直接拉線，稍後在右側修改標題'))
        self.c.focus_set()
        x,y=self.pos(k)
        if min(x,y)<0 or x+W*self.z>self.c.winfo_width() or y+H*self.z>self.c.winfo_height():self.fit()

    def remove(self):
        if not self.sel or self.sel[0] not in ('node','edge'):return
        self.sync()
        t,k=self.sel
        if t=='node' and k==self.d.get('start'):return
        self.mark()
        if t=='node':drop_node(self.d,k)
        else:self.d['relations'].pop(k)
        self.sel=None
        self.refresh()

    def render_tree(self):
        t=self.tree
        folders=['',*sorted(self.d.get('folders',[]))]
        expanded={f for f in folders if t.exists('f'+f) and t.item('f'+f,'open')}
        t.delete(*t.get_children())
        for f in folders:
            parent,_,name=f.rpartition('/')
            opened=not f or f in expanded or (self.scope or '').startswith(f+'/') or self.scope==f
            t.insert('f'+parent if f else '','end',iid='f'+f,text=name or tr('根目錄'),open=opened,tags=('folder',))
        self.node_keys={}
        for k,ident in md_ids(self.d).items():
            self.node_keys[ident]=k
            t.insert('f'+self.d.get('node_dirs',{}).get(k,''),0 if k==self.d.get('start') else 'end',iid=ident,text=k)
            if self.sel==('node',k):
                t.selection_set(ident)
                t.focus(ident)
                t.see(ident)
        if self.sel and self.sel[0]=='folder':
            ident='f'+self.sel[1]
            t.selection_set(ident)
            t.focus(ident)
            t.see(ident)

    def current_folder(self):
        selection=self.tree.selection()
        if not selection:return self.scope or ''
        item=selection[0]
        return (item if item.startswith('f') else self.tree.parent(item))[1:]

    def add_folder(self):
        parent=self.current_folder()
        name=msg.askstring(tr('＋ 資料夾'),(parent or tr('根目錄'))+' /',parent=self.r)
        if name is None:return
        dest=posixpath.join(parent,name)
        try:
            if '/' in name:raise ValueError(tr('資料夾名稱無效或重複'))
            candidate=dict(self.d,folders=[*self.d.get('folders',[]),dest])
            check_folders(candidate)
            if not self.path and not self.save():return
            ensure_dirs(candidate,folder(self.path))
            self.sync()
            self.mark()
            self.d['folders']=candidate['folders']
            self.sel=None
            self.refresh()
            self.tree.selection_set('f'+dest)
            self.tree.see('f'+dest)
            self.tip.config(text=str(folder(self.path)/dest))
        except (ValueError,OSError) as ex:msg.showerror('AIL Studio',str(ex))

    def move_menu(self):
        item=self.tree.selection()
        if not item or item[0] not in self.node_keys or self.node_keys[item[0]]==self.d.get('start'):
            msg.showinfo('AIL Studio',tr('請先選取 START 以外的節點'))
            return
        def move(dest):
            self.sync()
            key=next(name for name,ident in self.d['file_ids'].items() if ident==item[0])
            self.mark()
            mapping=self.d.setdefault('node_dirs',{})
            if dest:mapping[key]=dest
            else:mapping.pop(key,None)
            self.sel=('node',key)
            self.refresh()
            self.fit()
        if hasattr(self.tree,'popup'):self.tree.popup.destroy()
        menu=self.tree.popup=ui.Menu(self.tree)
        for f in ['',*sorted(self.d.get('folders',[]))]:
            menu.add_command(label=f or tr('根目錄'),command=lambda dest=f:move(dest))
        menu.tk_popup(*self.r.winfo_pointerxy())

    def locate(self,e):
        selection=self.tree.selection()
        if not selection:return
        ident=selection[0]
        if ident.startswith('f'):
            self.inspect_folder(ident[1:])
            return
        if ident not in self.node_keys:return
        self.locate_node(self.node_keys[ident])

    def open_tree_node(self,event):
        ident=self.tree.identify_row(event.y)
        if ident.startswith('f'):
            self.navigate(ident[1:])
            return 'break'
        key=self.node_keys.get(ident)
        if key is None:return
        self.locate_node(key)
        self.read_description()
        return 'break'

    def locate_node(self,k):
        if self.sel==('node',k):return
        self.sync()
        self.sel=('node',k)
        self.refresh()
        x,y=self.pos(k)
        width,height=self.c.winfo_width(),self.c.winfo_height()
        if x<0 or x+W*self.z>width or y<0 or y+H*self.z>height:
            self.ox+=width/2-x-W*self.z/2
            self.oy+=height/2-y-H*self.z/2
            self.draw()

    def open_search(self,event=None):
        win=self.search_window
        if win is not None and win.winfo_exists():
            win.lift()
            return 'break'
        self.apply()
        records=project_search_records(self.d)
        win=self.search_window=ui.window(self.r)
        win.title(tr('全專案搜尋'))
        win.transient(self.r)
        win.geometry('650x440')
        win.minsize(460,320)
        label(win,tr('全專案搜尋'),20,INK,True,padx=18,pady=(16,4),anchor='w')
        label(win,tr('搜尋名稱、資料夾或說明'),13,MUTED,padx=18,pady=(0,10),anchor='w')
        query=tk.StringVar(master=win)
        entry=tk.Entry(win,textvariable=query,font=font(16),relief='flat',bg=color(BG),fg=color(INK),
                       insertbackground=color(INK),selectbackground=color(ui.SELECTION),
                       selectforeground=color(INK),highlightthickness=1,highlightbackground=color(LINE),
                       highlightcolor=color(TEAL))
        entry.pack(fill='x',padx=18,ipady=8)
        hint=label(win,'',13,MUTED,side='bottom',fill='x',padx=18,pady=(0,14))
        outer=row(win,fill='both',expand=True,padx=18,pady=12)
        tree=ttk.Treeview(outer,columns=('path',),show='tree headings',style='AIL.Treeview',selectmode='browse')
        tree.heading('#0',text=tr('結果'))
        tree.heading('path',text=tr('位置'))
        tree.column('#0',width=260,minwidth=150)
        tree.column('path',width=300,minwidth=150)
        scroll=ttk.Scrollbar(outer,command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y')
        tree.pack(fill='both',expand=True)
        found=[]

        def update(*_):
            found[:]=search_project(records,query.get())
            tree.delete(*tree.get_children())
            for index,(kind,_,name,path,_) in enumerate(found):
                prefix=tr('資料夾') if kind=='folder' else tr('節點')
                tree.insert('','end',iid=str(index),text=prefix+' · '+name,values=(path or tr('總覽'),))
            if found:
                tree.selection_set('0')
                tree.focus('0')
            hint.config(text=tr('↑↓ 選擇   Enter 跳轉   Esc 關閉') if found else tr('沒有符合的結果。'))

        def step(delta):
            if found:
                index=min(len(found)-1,max(0,int(tree.focus() or '0')+delta))
                tree.selection_set(str(index))
                tree.focus(str(index))
                tree.see(str(index))
            return 'break'

        def jump(item=None):
            item=item if item is not None else tree.focus()
            if not item:return 'break'
            kind,key,_,path,_=found[int(item)]
            win.destroy()
            if kind=='folder':self.navigate(key)
            else:
                if self.scope is None:self.navigate(path)
                self.locate_node(key)
            return 'break'

        query.trace_add('write',update)
        entry.bind('<Up>',lambda e:step(-1))
        entry.bind('<Down>',lambda e:step(1))
        win.bind('<Return>',lambda e:jump())
        win.bind('<Escape>',lambda e:win.destroy())
        tree.bind('<Double-Button-1>',lambda e:jump(tree.identify_row(e.y)))
        update()
        win.grab_set()
        entry.focus_set()
        return 'break'

    def zoom(self,f,x=None,y=None):
        if x is None:x,y=self.c.winfo_width()/2,self.c.winfo_height()/2
        old=self.z
        self.z=max(.12,min(2,old*f))
        self.ox=x-(x-self.ox)*self.z/old
        self.oy=y-(y-self.oy)*self.z/old
        self.draw()

    def fit(self):
        points=[self.overview_positions.get(k,self.d['entities'][k][:2]) for k in self.visible]
        points.extend(v[:2] for v in self.cards.values())
        points.extend((x+W,y+H) for x,y in points[:])
        points.extend((x,y) for route,_,_ in self.overview_routes for x,y in route)
        if not points:
            self.z,self.ox,self.oy=1,0,0
            self.draw()
            return
        xs,ys=zip(*points)
        w,h=self.c.winfo_width(),self.c.winfo_height()
        a,b=max(xs)-min(xs),max(ys)-min(ys)
        self.z=max(.06,min(1,(w-72)/a,(h-90)/b))
        self.ox=(w-a*self.z)/2-min(xs)*self.z
        self.oy=(h-b*self.z)/2-min(ys)*self.z
        self.draw()

    def leave(self):
        self.sync()
        if self.d==self.saved:return True
        choice=msg.askyesnocancel('AIL Studio',tr('要先儲存目前專案嗎？'))
        return choice is False or (choice is True and self.save())

    def change(self,d,path=None,revision=None,*,confirmed=False):
        if not confirmed and not self.leave():return
        md_ids(d)
        self.path=path
        self.disk_revision=revision if revision is not None else (live.current(path) if path else None)
        self.reload_btn.config(text=tr('同步'))
        self.d=d
        self.saved=deepcopy(d) if path else None
        self.history.clear()
        self.future.clear()
        self.scope=''
        self.rendered_scope=''
        self.viewports.clear()
        self.tree.delete(*self.tree.get_children())
        self.sel=('node',d['start']) if d.get('start') else None
        self.refresh()
        self.r.update_idletasks()
        self.fit()

    def import_source(self,refresh=False):
        try:
            self.apply()
            if refresh:
                if (not self.path or self.d!=self.saved) and not self.save():return
                target=Path(self.path)
            else:
                if not self.leave():return
                root=fd.askdirectory(mustexist=True,title=tr('選擇程式專案目錄'))
                if not root:return
                target=fd.asksaveasfilename(initialfile=Path(root).name+'-architecture.ail',
                    defaultextension='.ail',filetypes=[('AIL','*.ail')])
                if not target:return
                target=Path(target)
            if refresh:
                root=self.source_roots.get(str(target))
                if not root:
                    root=fd.askdirectory(mustexist=True,title=tr('選擇程式專案目錄')+' · '+self.d['code_map']['root'])
                if not root:return
            d,report=code_map.import_code(root,target,self.disk_revision if refresh else None)
            self.source_roots[str(target)]=root
            if refresh:self.sync_external()
            else:
                self.change(d,str(target),report['revision'],confirmed=True)
            self.tip.config(text=f"模組 {report['modules']} · 引用 {report['imports']} · 解析 {len(report['analyzed'])} · 移除 {len(report['removed'])} · 文件更新 {report['pages_updated']}")
        except Exception as ex:msg.showerror(tr('無法開啟'),str(ex))

    def directory_menu(self):
        def choose(mode):
            root=fd.askdirectory(mustexist=True)
            if not root:return
            try:self.change(directory_project(root,mode))
            except Exception as ex:msg.showerror(tr('無法開啟'),str(ex))
        btn=self.directory_button
        if hasattr(btn,'popup'):btn.popup.destroy()
        menu=btn.popup=ui.Menu(btn)
        menu.add_command(label=tr('匯入既有程式專案'),command=self.import_source)
        menu.add_command(label=tr('依目錄分類'),command=lambda:choose(False))
        menu.add_command(label=tr('依副檔名分類'),command=lambda:choose(True))
        menu.tk_popup(btn.winfo_rootx(),btn.winfo_rooty()+btn.winfo_height())

    def open(self,new=False):
        try:
            if new:
                name=msg.askstring(tr('新增專案'),tr('專案名稱'))
                if name is not None:self.change(project(name))
            else:
                p=fd.askopenfilename(filetypes=[('AIL','*.ail')])
                if p:
                    raw=Path(p).read_bytes()
                    self.change(validate(json.loads(raw)),p,live.revision(raw))
        except Exception as ex:msg.showerror(tr('無法開啟'),str(ex))

    def export_menu(self):
        menu=ui.Menu(self.export_btn)
        menu.add_command(label=tr('單檔 · 完整規格 Markdown'),command=lambda:self.save(True,True))
        menu.add_command(label=tr('分檔 · 索引與節點 Markdown'),command=self.split)
        menu.add_command(label=tr('單檔 · 可瀏覽 HTML 架構圖'),command=self.export_html)
        menu.tk_popup(self.export_btn.winfo_rootx(),self.export_btn.winfo_rooty()+self.export_btn.winfo_height())

    def export_html(self):
        self.apply()
        path=fd.asksaveasfilename(parent=self.r,defaultextension='.html',
                                   filetypes=[('HTML','*.html')],
                                   initialfile=Path(self.path).stem if self.path else 'architecture')
        if not path:return False
        try:
            file=Path(path)
            if file.suffix.lower() not in ('.html','.htm'):raise ValueError(tr('請選擇 .html 檔案'))
            file.write_text(export_architecture(validate(self.d)),encoding='utf8')
            self.tip.config(text=tr('已匯出 HTML')+'  ·  '+str(file))
            return True
        except (ValueError,OSError) as ex:
            msg.showerror(tr('無法儲存'),str(ex))
            return False

    def split(self,focus=False):
        self.apply()
        try:
            dependencies(self.d)
            md_ids(self.d)
            if not self.path or self.d!=self.saved:
                if not msg.askokcancel('AIL Studio',tr('分檔前需儲存專案。文件會放在專案旁的 .spec 資料夾。')):return
                if not self.save():return
            base=folder(self.path)
            with live.writing(self.path,self.disk_revision):
                names,count=export_pages(self.d,base)
            self.tip.config(text=tr('已更新文件數：')+str(count)+'   ·   '+str(base))
            if focus and self.sel and self.sel[0]=='node':
                self.note_editor(base/names[self.sel[1]])
            else:
                msg.showinfo('Markdown',tr('已更新文件數：')+str(count)+'\n'+str(base/'INDEX.md')+'\n\n'+tr('選取節點後，按「節點文件」補充說明。'))
        except Exception as ex:msg.showerror(tr('無法儲存'),str(ex))

    def read_description(self):
        self.sync()
        if self.description_window is None or not self.description_window.winfo_exists():
            win=self.description_window=ui.window(self.r,BG)
            width=min(560,win.winfo_screenwidth())
            x=win.winfo_screenwidth()-width
            win.geometry(f'{width}x620+{x}+80')
            win.minsize(340,300)
            bar=row(win,fill='x')
            self.description_edit=button(bar,tr('編輯敘述'),self.edit_description,fg=TEAL)
            self.description_reader=Reader(win)
            self.description_reader.pack(fill='both',expand=True)
            for text,delta in [('A＋',2),('A－',-2)]:
                button(bar,text,lambda delta=delta:self.description_reader.zoom(delta),side='right')
            win.bind('<Escape>',lambda e:win.destroy())
            self.description_content=None
        self.refresh_description()
        self.description_window.lift()

    def refresh_description(self):
        win=self.description_window
        if win is None or not win.winfo_exists():return
        selected=self.sel and self.sel[0]=='node'
        self.description_edit.config(state='normal' if selected and 'description' in self.inputs else 'disabled')
        if selected:
            key=self.sel[1]
            edges=self.d['relations']+(code_map.edges(self.d) if 'code_map' in self.d else [])
            incoming='、'.join(dict.fromkeys(a for a,_,b in edges if b==key)) or '—'
            outgoing='、'.join(dict.fromkeys(b for a,_,b in edges if a==key)) or '—'
            body=description(self.d,key)
            if key==self.d.get('start') and not body:body=self.d.get('summary','')
            content='\n\n'.join(part for part in [f'# {key}',tr('上游')+'  '+incoming,
                               tr('下游')+'  '+outgoing,body,code_map.node_facts(self.d,key)] if part)
            title=key+' · '+tr('節點閱讀')
        else:
            title=tr('節點閱讀')
            content=tr('在畫布或左側清單點選節點。')
        if (title,content)!=self.description_content:
            win.title(title)
            self.description_reader.render(content)
            self.description_content=(title,content)

    def edit_description(self):
        source=self.inputs['description']
        def update(value):
            source.delete('1.0','end')
            source.insert('1.0',value)
            self.apply()
        title=self.inputs['title'].get('1.0','end-1c')
        self.document(title,'# '+title,source.get('1.0','end-1c'),update)

    def note_editor(self,path):
        raw,note=unpack_md(path)
        body=raw.split('\n',1)[1].partition(NOTES+'\n')[0].rstrip().rsplit('\n## ',1)[0]
        def update(value):
            content=raw.partition(NOTES+'\n')[0]+NOTES+'\n'+value
            if raw!=content:write_md(path,content,raw)
        self.document(str(path),body,note,update,path)

    def document(self,title,body,initial,update,path=None):
        win=ui.window(self.r,BG)
        win.title(title)
        win.geometry(f'{min(900,win.winfo_screenwidth()-60)}x{min(780,win.winfo_screenheight()-100)}')
        win.minsize(620,450)
        win.transient(self.r)
        win.grab_set()
        top=row(win,fill='x',pady=(0,1))
        foot=row(win,side='bottom',fill='x')
        page=row(win,fill='both',expand=True,padx=22,pady=14)
        header=row(page,fill='x',padx=18,pady=(12,4))
        status=label(foot,'',13,MUTED,side='left',padx=18)
        def count(value):
            status.config(text=('●  ' if value!=initial else '')+str(len(value))+' '+tr('字元')+'    ·    '+tr('行首輸入 / 插入區塊'))
        if path:
            generated=Reader(page,compact=True)
            generated.pack(fill='x',padx=12)
            generated.text.configure(height=7)
            generated.render(body)
            label(page,tr('補充說明'),15,TEAL,True,padx=26,pady=4,anchor='w')
            label(header,tr('自動產生區唯讀'),13,MUTED,side='left')
        else:
            label(header,title,22,INK,True,side='left').config(wraplength=520)
            key=self.sel[1]
            connections=self.d['relations']+(code_map.edges(self.d) if 'code_map' in self.d else [])
            incoming=[a for a,_,b in connections if b==key]
            outgoing=[b for a,_,b in connections if a==key]
            facts=code_map.node_facts(self.d,key)
            context=tr('被引用' if facts else '上游')+'  '+('、'.join(incoming) or '—')+'     →     '+tr('引用' if facts else '下游')+'  '+('、'.join(outgoing) or '—')
            label(page,context,13,TEAL,anchor='w',padx=20,pady=5).config(wraplength=530,justify='left')
            if facts:
                generated=Reader(page,compact=True)
                generated.pack(fill='both',expand=True,padx=12)
                generated.text.configure(height=7)
                generated.render(facts)
                label(page,tr('人工說明'),15,TEAL,True,padx=26,pady=4,anchor='w')
        editor=BlockEditor(page,initial,changed=count)
        editor.pack(fill='both',expand=True,padx=10,pady=(4,12))
        value=editor.value
        button(top,tr('＋ 區塊'),editor.menu,BG,TEAL,padx=10,pady=8)
        for text,cmd in [('H1',lambda:editor.set_type('# ')),('H2',lambda:editor.set_type('## ')),
                         ('B',lambda:editor.inline('**')),('☐',lambda:editor.set_type('- [ ] ')),
                         ('</>',lambda:editor.inline(chr(96))),('↑',lambda:editor.move(-1)),
                         ('↓',lambda:editor.move(1))]:
            button(top,text,cmd)
        def zoom(n):
            editor.zoom(n)
            if path or facts:generated.zoom(n)
        for text,n in [('A＋',2),('A－',-2)]:
            button(top,text,lambda n=n:zoom(n),WHITE,TEAL,'right')
        if path:
            def copy_path():
                win.clipboard_clear()
                win.clipboard_append(str(path.absolute()))
                cp.config(text=tr('已複製'))
            cp=button(header,tr('複製路徑'),copy_path,BG,TEAL,'right',padx=12)
        def commit():
            try:
                if value()!=initial:update(value())
                win.destroy()
            except Exception as ex:msg.showerror('Markdown',str(ex),parent=win)
        def close():
            if value()==initial:return win.destroy()
            save=msg.askyesnocancel('Markdown',tr('要保留本次修改嗎？'),parent=win)
            if save:commit()
            elif save is False:win.destroy()
        win.protocol('WM_DELETE_WINDOW',close)
        win.bind('<Control-s>',lambda e:commit())
        win.bind('<Escape>',lambda e:close())
        button(foot,tr('儲存') if path else tr('套用變更'),commit,TEAL,WHITE,'right',padx=16,pady=10)
        button(foot,tr('關閉'),close,WHITE,MUTED,'right')
        editor.text.focus_set()

    def save(self,other=False,agent=False):
        self.apply()
        ext='.md' if agent else '.ail'
        p=self.path
        if other or not p:
            p=fd.asksaveasfilename(defaultextension=ext,filetypes=[('Document','*'+ext)])
        if not p:return False
        try:
            if agent and (Path(p).suffix.lower()!='.md' or p==self.path):raise ValueError(tr('請選擇 .md 檔案'))
            if agent and Path(p).exists() and Path(p).read_bytes()[:32].lstrip(b'\xef\xbb\xbf').startswith(b'<!-- AIL:generated'):
                raise ValueError(tr('請另選單檔輸出位置'))
            if agent:
                Path(p).write_text(full_md(self.d,self.path),encoding='utf8')
            else:
                validate(self.d)
                same=self.path and Path(p).resolve()==Path(self.path).resolve()
                expected=self.disk_revision if same else live.current(p)
                with live.writing(p,expected):
                    if self.d.get('folders'):ensure_dirs(self.d,folder(p))
                    self.disk_revision=live.write_canvas(p,self.d,expected)
                self.saved=deepcopy(self.d)
                self.path=p
                self.reload_btn.config(text=tr('同步'))
            self.tip.config(text=tr('已儲存   ')+p)
            self.draw()
            return True
        except Exception as ex:msg.showerror(tr('無法儲存'),str(ex))
        return False

if __name__=='__main__':
    if sys.argv[1:2]==['--mcp']:
        from ail_mcp import run
        run(sys.argv[2:])
        sys.exit(0)
    if '--smoke-test' not in sys.argv:
        language.load()
        ui.load()
    root=tk.Tk()
    app=Studio(root)
    if '--smoke-test' not in sys.argv:app.start_http_at_launch()
    if '--smoke-test' in sys.argv:
        root.update()
        assert app.c.find_all() and app.sel==('node','START')
        app.mcp_settings()
        root.update()
        settings=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
        box=next(w for w in settings.winfo_children() if isinstance(w,tk.Text))
        config=json.loads(box.get('1.0','end-1c'))['mcpServers']['ail-studio']
        assert Path(config['command'])==Path(sys.executable)
        if getattr(sys,'frozen',False):assert config['args']==['--mcp']
        settings.destroy()
        click=SimpleNamespace(x_root=app.c.winfo_rootx()-30,y_root=app.c.winfo_rooty()+10)
        app.create('Entity',click)
        app.create('Entity',click)
        assert app.sel==('node','Entity 2')
        link(app.d,'Entity 1','Entity 2')
        title=app.inputs['title']
        title.delete('1.0','end')
        title.insert('1.0','第二步')
        app.apply()
        assert app.d['relations'][0][2]=='第二步'
        app.saved=deepcopy(app.d)
        before=deepcopy(app.d)
        app.switch_language(False)
        root.update()
        assert app.d==before and 'Fetch quotes' in quotes()['entities']
        assert '## Execution plan' in brief(demo())
        app.switch_language(False)
        root.update()
        assert app.d==before and tr('## 執行計畫') in brief(demo())
        app.change(demo())
        root.update()
        def point(k,port=False):
            x,y=app.pos(k)
            return SimpleNamespace(x=x+app.z*(W if port else W/2),y=y+app.z*H/2)
        app.press(point(tr('取得行情'),True))
        app.move(point(tr('合併報表')))
        app.release(point(tr('合併報表')))
        assert app.sel==('edge',4)
        app.inputs['name'].delete('1.0','end')
        app.inputs['name'].insert('1.0','direct')
        app.press(point(tr('取得行情')))
        app.inputs['description'].insert('end','test note')
        app.apply()
        assert 'test note' in brief(validate(json.loads(json.dumps(app.d))))
        assert app.d['relations'][-1]==[tr('取得行情'),'direct',tr('合併報表')]
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            app.path=str(Path(temp)/'sample.ail')
            assert app.save()
            app.split(True)
            root.update()
            win=next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
            assert win.title().endswith('.md')
            win.destroy()
        app.preview()
        root.after(2300,root.quit)
        root.mainloop()
        app.undo()
        app.undo(True)
        app.fit()
        root.update()
        workflow=project('Decision smoke test')
        workflow['entities'].update({'Check':[350,200,'',''],
                                     'Accept':[720,100,'',''],
                                     'Reject':[720,350,'','']})
        workflow['folders']=['Flow']
        workflow['node_dirs']={k:'Flow' for k in ('Check','Accept','Reject')}
        workflow['shapes']={'Check':'decision'}
        link(workflow,'START','Check')
        app.change(workflow,confirmed=True)
        assert app.overview_routes and list(app.visible)==['START']
        x,y,_=app.cards['Flow']
        folder_point=SimpleNamespace(x=app.ox+(x+40)*app.z,y=app.oy+(y+40)*app.z)
        app.press(folder_point)
        assert app.scope=='' and app.sel==('folder','Flow')
        app.inputs['level_description'].insert('1.0','Smoke test folder description')
        app.open_canvas_node(folder_point)
        assert app.scope=='Flow' and level_description(app.d,'Flow')=='Smoke test folder description'
        for branch,target,name in [('yes','Accept',tr('是')),('no','Reject',tr('否'))]:
            x,y=app.output_ports('Check')[branch]
            app.press(SimpleNamespace(x=x,y=y))
            app.move(point(target))
            app.release(point(target))
            assert app.d['relations'][-1]==['Check',name,target]
        app.press(point('Accept'))
        app.release(point('Accept'))
        app.open_canvas_node(point('Accept'))
        reader=app.description_window
        assert reader and reader.title().startswith('Accept')
        app.press(point('Reject'))
        app.release(point('Reject'))
        assert app.description_window is reader and reader.title().startswith('Reject')
        app.inputs['description'].insert('end','draft')
        for theme in ('dark','light'):
            app.switch_theme(persist=False)
            assert ui.name==theme and app.c['bg']==color(BG)
            assert app.description_reader.text['bg']==color(WHITE)
            assert app.inputs['description'].get('1.0','end-1c')=='draft'
        app.c.focus_force()
        app.c.event_generate('<Control-k>')
        root.update()
        search=app.search_window
        entry=next(w for w in search.winfo_children() if isinstance(w,tk.Entry))
        entry.insert(0,'Accept')
        entry.focus_force()
        entry.event_generate('<Return>')
        root.update()
        assert app.sel==('node','Accept') and not search.winfo_exists()
        from unittest.mock import patch
        with TemporaryDirectory() as temp:
            target=Path(temp)/'architecture.html'
            with patch.object(fd,'asksaveasfilename',return_value=str(target)):
                assert app.export_html()
            html=target.read_text(encoding='utf8')
            data=json.loads(html.split('<script id="data" type="application/json">')[1].split('</script>')[0])
            assert data['levels']['Flow']['description']=='Smoke test folder description'
            assert data['nodes']['Accept']['folder']=='Flow'
        if getattr(sys,'frozen',False):
            import socket
            import httpx
            with socket.socket() as reserve:
                reserve.bind(('127.0.0.1',0))
                port=reserve.getsockname()[1]
            with TemporaryDirectory() as temp:
                settings=http_mcp.HTTPSettings(enabled=True,auto_start=True,port=port,token=http_mcp.new_token())
                config_file=Path(temp)/'http.json'
                http_mcp.save(settings,config_file)
                with patch.object(http_mcp,'SETTINGS_PATH',config_file):
                    app.start_http_at_launch()
                deadline=monotonic()+8
                while app.http_service.status[0]=='正在啟動' and monotonic()<deadline:
                    root.update()
                    sleep(.03)
                try:
                    assert app.http_service.status[0]=='執行中',app.http_service.status
                    with httpx.Client(trust_env=False,timeout=3) as client:
                        assert client.get(settings.url).status_code==401
                        response=client.post(settings.url,
                            headers={'Authorization':'Bearer '+settings.token,
                                     'Accept':'application/json, text/event-stream'},
                            json={'jsonrpc':'2.0','id':1,'method':'tools/list'})
                        assert response.status_code==200
                        events=(json.loads(line[5:]) for line in response.iter_lines() if line.startswith('data:'))
                        reply=next(event for event in events if event.get('id')==1)
                        assert len(reply['result']['tools'])==6
                finally:
                    app.saved=deepcopy(app.d)
                    app.close()
                    root.mainloop()
                with socket.socket() as released:
                    released.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                    released.bind(('127.0.0.1',port))
        else:root.destroy()
    else:root.mainloop()

