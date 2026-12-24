"""Markdown views and direct block editing backed by a lossless Tk text buffer."""
import re
import tkinter as tk
from tkinter import ttk
from language import tr
import appearance as ui
from appearance import color


class Reader(tk.Frame):
    def __init__(self, parent, compact=False):
        super().__init__(parent, bg=color(ui.SURFACE))
        self.compact = compact
        self.size = 15 if compact else 18
        self.text = tk.Text(self, bg=color(ui.SURFACE), fg=color(ui.INK), relief='flat', width=1,
                            height=1, wrap='word', padx=10 if compact else 44, pady=12,
                            selectbackground=color(ui.SELECTION), selectforeground=color(ui.INK),
                            cursor='arrow', highlightthickness=0)
        scroll = self.scroll = ttk.Scrollbar(self, command=self.text.yview)
        scroll.pack(side='right', fill='y')
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(fill='both', expand=True)
        self.zoom(0)

    def zoom(self, delta):
        n = self.size = max(13, min(28, self.size + delta))
        t = self.text
        family = 'Microsoft JhengHei UI'
        t.configure(font=(family,-n), spacing1=3, spacing2=n//3, spacing3=4)
        for level, extra in enumerate((12, 5, 2), 1):
            t.tag_configure(str(level), font=(family,-(n+extra),'bold'),
                            foreground=color(ui.INK) if level == 1 else color(ui.ACCENT),
                            spacing1=12 if self.compact else 20, spacing3=8)
        t.tag_configure('item', lmargin1=4, lmargin2=23)
        t.tag_configure('quote', foreground=color(ui.MUTED), lmargin1=15, lmargin2=15,
                        background=color(ui.CANVAS))
        t.tag_configure('bold', font=(family,-n,'bold'), foreground=color(ui.INK))
        t.tag_configure('code', font=('Consolas',-n), background=color(ui.CANVAS),
                        foreground=color(ui.BLUE), spacing1=2, spacing3=2)
        t.tag_configure('ref', foreground=color(ui.ACCENT))
        t.tag_configure('paragraph', spacing1=12)

    def refresh_palette(self):
        self.zoom(0)
        if hasattr(self,'rail'):
            self.text.tag_configure('checked',foreground=color(ui.MUTED))
            self.text.tag_configure('pre',background=color(ui.CANVAS))
            self.draw_rail()

    def render(self, source):
        t = self.text
        t.configure(state='normal')
        t.delete('1.0','end')
        fenced = False
        paragraph = False
        for line in source.splitlines():
            if line.lstrip().startswith('```'):
                fenced = not fenced
                continue
            if fenced:
                t.insert('end',line+'\n','code')
                continue
            if not line.strip():
                paragraph = True
                continue
            tag = 'paragraph' if paragraph else 'body'
            paragraph = False
            heading = re.match(r'^(#{1,6})\s+(.+)',line)
            if heading:
                tag, line = str(min(3,len(heading[1]))), heading[2]
            elif re.match(r'^\s*[-*+]\s+',line):
                tag = 'item'
                line = re.sub(r'^\s*[-*+]\s+', '•  ', line)
                line = re.sub(r'^•  \[([xX ])\] ',lambda m:'☐  ' if m[1]==' ' else '☑  ',line)
            elif line.startswith('> '):
                tag, line = 'quote', line[2:]
            elif re.match(r'^\d+\. ',line):
                tag = 'item'
            for part in re.split(r'(`[^`]+`|\*\*.+?\*\*|\[[^\]]+\]\([^)]+\))',line):
                style = [tag]
                if len(part)>2 and part.startswith('`') and part.endswith('`'):
                    part = part[1:-1]
                    style.append('code')
                elif len(part)>4 and part.startswith('**') and part.endswith('**'):
                    part = part[2:-2]
                    style.append('bold')
                elif re.fullmatch(r'\[[^\]]+\]\([^)]+\)',part):
                    part = part[1:part.index(']')]
                    style.append('ref')
                if part:t.insert('end',part,tuple(style))
            t.insert('end','\n',tag)
        t.configure(state='disabled')
        t.yview_moveto(0)


PREFIX = re.compile(r'^(#{1,6} |[ \t]*[-*+] (?:\[[ xX]\] )?|> |\d+\. )')
INLINE = re.compile(r'(\*\*[^*\n]+\*\*|`[^`\n]+`|\[[^\]]+\]\([^)]+\))')
KINDS = [('內文',''),('標題 1','# '),('標題 2','## '),('標題 3','### '),
         ('項目清單','- '),('編號清單','1. '),('待辦事項','- [ ] '),('引用','> ')]
TEMPLATES = {
    '元件規格': '## 元件職責\n負責範圍：\n不處理：\n\n## 邊界與相依\n- 上游輸入：\n- 下游輸出：\n- 資料擁有者：\n\n## 品質需求\n- 延遲與吞吐量：\n- 可用性與降級行為：\n- 監控指標：',
    '介面契約': '## 介面契約\n呼叫端 → 提供端：\n協定、路徑與版本：\n驗證與授權：\n\n### 請求\n- 必填欄位與型別：\n\n### 回應\n- 成功範例：\n- 錯誤碼與處理方式：\n\n### 失敗處理\n逾時、重試與冪等性：',
    '架構決策 ADR': '## 架構決策\n狀態：提案中\n日期與負責人：\n\n### 背景與限制\n\n### 候選方案\n- 方案 A：\n- 方案 B：\n\n### 決策與理由\n\n### 影響與風險\n\n### 回復方案',
    '驗收條件': '## 驗收條件\n- [ ] 正常流程符合介面契約\n- [ ] 權限不足時拒絕存取\n- [ ] 下游逾時有明確處理\n- [ ] 負載測試達到約定指標\n- [ ] 可從監控追蹤失敗原因',
}


class BlockEditor(Reader):
    """Logical lines are blocks. Formatting characters stay in the undo buffer."""
    def __init__(self, parent, source='', compact=False, changed=None):
        super().__init__(parent, compact)
        self.changed = changed
        self.blocks = {}
        self.pending = None
        t = self.text
        t.configure(cursor='xterm', undo=True, maxundo=200, padx=4, insertbackground=color(ui.ACCENT),
                    exportselection=False, width=1)
        self.rail = tk.Canvas(self, width=42 if compact else 64, height=1, bg=color(ui.SURFACE),
                              highlightthickness=0, cursor='hand2')
        self.rail.pack(side='left', fill='y', before=t)
        self.rail.bind('<Button-1>', self.rail_click)
        self.rail.bind('<B1-Motion>', self.rail_drag)
        self.rail.bind('<ButtonRelease-1>', self.rail_drop)
        self.drag = None
        t.configure(yscrollcommand=self.scrolled)
        t.tag_configure('hidden', elide=True)
        t.tag_configure('checked', foreground=color(ui.MUTED), overstrike=True)
        t.tag_configure('pre', background=color(ui.CANVAS), font=('Consolas',-self.size))
        t.tag_raise('sel')
        t.insert('1.0',source)
        t.mark_set('insert','1.0')
        t.edit_reset()
        t.edit_modified(False)
        t.bind('<<Modified>>', self.modified)
        t.bind('<Return>',self.enter)
        t.bind('<BackSpace>',self.backspace)
        t.bind('<KeyPress-slash>',self.slash)
        t.bind('<Control-b>',lambda e:self.inline('**'))
        t.bind('<Alt-Up>',lambda e:self.move(-1))
        t.bind('<Alt-Down>',lambda e:self.move(1))
        t.bind('<Control-d>',lambda e:self.duplicate())
        t.bind('<Home>',self.home)
        t.bind('<KeyRelease>',lambda e:self.draw_rail())
        t.bind('<ButtonRelease-1>',lambda e:self.draw_rail())
        self.paint()
        self.home()

    def zoom(self,delta):
        super().zoom(delta)
        self.text.tag_configure('pre',font=('Consolas',-self.size))

    def value(self):
        return self.text.get('1.0','end-1c')

    def line(self):
        return int(self.text.index('insert').split('.')[0])

    def modified(self,event):
        if self.text.edit_modified():
            self.text.edit_modified(False)
            if self.pending is None:
                self.pending = self.after_idle(self.paint)

    def paint(self):
        self.pending = None
        t = self.text
        for tag in t.tag_names():
            if tag != 'sel':
                t.tag_remove(tag,'1.0','end')
        self.blocks.clear()
        fenced = False
        source = self.value()
        for i, line in enumerate(source.split('\n'),1):
            start, end = f'{i}.0', f'{i}.end'
            if line.lstrip().startswith('```'):
                fenced = not fenced
                t.tag_add('pre',start,end+' +1c')
                t.tag_add('hidden',start,end)
                self.blocks[i] = ('','```')
                continue
            if fenced:
                t.tag_add('pre',start,end+' +1c')
                self.blocks[i] = ('','code')
                continue
            match = PREFIX.match(line)
            pre = match[0] if match else ''
            marker = ''
            if pre:
                t.tag_add('hidden',start,f'{i}.{len(pre)}')
                if pre.startswith('#'):
                    t.tag_add(str(min(3,len(pre)-1)),start,end+' +1c')
                elif pre.startswith('>'):
                    marker = '❯'
                    t.tag_add('quote',start,end+' +1c')
                elif '[' in pre:
                    marker = '☐' if '[ ]' in pre else '☑'
                    if marker == '☑':
                        t.tag_add('checked',start,end)
                else:
                    marker = pre.strip() if pre[0].isdigit() else '•'
            self.blocks[i] = (pre,marker)
            for m in INLINE.finditer(line,len(pre)):
                token = m[0]
                kind = 'bold' if token.startswith('*') else 'code' if token.startswith('`') else 'ref'
                left = 2 if kind=='bold' else 1
                right = token.index(']') if kind=='ref' else len(token)-left
                a = f'{start} +{m.start()}c'
                b = f'{start} +{m.end()}c'
                t.tag_add('hidden',a,f'{a} +{left}c')
                t.tag_add(kind,f'{a} +{left}c',f'{a} +{right}c')
                t.tag_add('hidden',f'{a} +{right}c',b)
        self.draw_rail()
        if self.changed:self.changed(source)

    def scrolled(self,first,last):
        self.scroll.set(first,last)
        self.draw_rail()

    def draw_rail(self):
        t, c = self.text, self.rail
        c.delete('all')
        self.hits = []
        width = int(c['width'])
        first = int(t.index('@0,0').split('.')[0])
        last = int(t.index(f'@0,{t.winfo_height()}').split('.')[0])
        for i in range(first,last+1):
            pre,marker = self.blocks.get(i,('',''))
            box = t.dlineinfo(f'{i}.{len(pre)}')
            if not box:continue
            y = box[1]+box[4]-self.size//3
            if marker not in ('code','```',''):
                c.create_text(width-12,y,text=marker,font=('Segoe UI Symbol',-self.size),
                              fill=color(ui.ACCENT))
            c.create_text(9,y,text='⋮⋮',font=('Segoe UI',-13),fill=color(ui.ACCENT) if i==self.line() else color(ui.MUTED))
            self.hits.append((i,y,marker))

    def rail_click(self,e):
        for i,y,marker in self.hits:
            if abs(y-e.y)>12:continue
            self.text.mark_set('insert',f'{i}.end')
            self.text.tag_remove('sel','1.0','end')
            if marker in ('☐','☑') and e.x>18:
                pre = self.blocks[i][0]
                self.set_type(re.sub(r'\[.\]','[x]' if marker=='☐' else '[ ]',pre))
            else:self.drag = (i,e.y)
            return

    def rail_drag(self,e):
        if not self.drag:return
        self.rail.delete('guide')
        if e.y<8:self.text.yview_scroll(-1,'units')
        if e.y>self.rail.winfo_height()-8:self.text.yview_scroll(1,'units')
        self.rail.create_line(0,e.y,64,e.y,fill=color(ui.ACCENT),width=3,tags='guide')

    def rail_drop(self,e):
        if not self.drag:return
        i,y = self.drag
        self.drag = None
        self.rail.delete('guide')
        if abs(e.y-y)<5:
            self.menu(e.x_root,e.y_root)
        elif self.hits:
            target = min(self.hits,key=lambda hit:abs(hit[1]-e.y))[0]
            self.move_to(i,target)

    def replace(self,a,b,data):
        t = self.text
        t.edit_separator()
        t.replace(a,b,data)
        t.edit_separator()
        t.focus_set()
        t.see('insert')
        return 'break'

    def prefix(self,i):
        line = self.text.get(f'{i}.0',f'{i}.end')
        m = PREFIX.match(line)
        return m[0] if m else ''

    def set_type(self,pre):
        t = self.text
        i = self.line()
        old = self.prefix(i)
        col = int(t.index('insert').split('.')[1])
        self.replace(f'{i}.0',f'{i}.{len(old)}',pre)
        t.mark_set('insert',f'{i}.{max(0,col-len(old))+len(pre)}')
        return 'break'

    def home(self,event=None):
        i = self.line()
        self.text.mark_set('insert',f'{i}.{len(self.blocks.get(i,("", ""))[0])}')
        self.text.see('insert')
        return 'break'

    def backspace(self,event):
        t = self.text
        if t.tag_ranges('sel'):return
        i = self.line()
        pre = self.blocks.get(i,('',''))[0]
        if pre and t.compare('insert','<=',f'{i}.{len(pre)}'):
            return self.set_type('')
        hidden = t.tag_prevrange('hidden','insert')
        if hidden and t.compare(hidden[1],'==','insert') and t.compare(hidden[0],'>',f'{i}.0'):
            t.mark_set('insert',hidden[0])

    def enter(self,event):
        i = self.line()
        t = self.text
        if t.tag_ranges('sel') or self.blocks.get(i,('',''))[1] in ('code','```'):return
        pre = self.prefix(i)
        if pre and t.get(f'{i}.0',f'{i}.end') == pre:
            return self.set_type('')
        if pre.startswith('#'):pre=''
        elif '[' in pre:pre=re.sub(r'\[.\]','[ ]',pre)
        elif pre and pre[0].isdigit():pre=f'{int(pre[:-2])+1}. '
        return self.replace('insert','insert','\n'+pre)

    def slash(self,event):
        i = self.line()
        if self.blocks.get(i,('',''))[1] in ('code','```'):return
        if self.text.get(f'{i}.0','insert') != self.prefix(i):return
        self.menu(literal=True)
        return 'break'

    def menu(self,x=None,y=None,literal=False):
        t = self.text
        if hasattr(self,'popup'):self.popup.destroy()
        m = self.popup = ui.Menu(self)
        if literal:
            m.add_command(label=tr('輸入 /'),command=lambda:self.replace('insert','insert','/'))
        for name,pre in KINDS:
            m.add_command(label=tr(name),command=lambda p=pre:self.set_type(p))
        m.add_command(label=tr('程式碼區塊'),command=self.code_block)
        for name,body in TEMPLATES.items():
            m.add_command(label=name,command=lambda s=body:self.template(s))
        for name,fn in [('↑  Alt+↑',lambda:self.move(-1)),('↓  Alt+↓',lambda:self.move(1)),
                        (tr('複製區塊'),self.duplicate),(tr('刪除區塊'),self.remove)]:
            m.add_command(label=name,command=fn)
        if x is None:
            t.see('insert')
            box = t.bbox('insert') or (0,0,0,20)
            x,y = t.winfo_rootx()+box[0],t.winfo_rooty()+box[1]+box[3]
        m.tk_popup(x,y)

    def template(self,body):
        i = self.line()
        t = self.text
        a = f'{i}.end'
        self.replace(a,a,('\n\n' if t.get(f'{i}.0',a) else '')+body)
        t.mark_set('insert',f'{i}.0')
        t.see('insert')

    def inline(self,mark):
        t = self.text
        if not t.tag_ranges('sel'):
            a,b = t.index('insert wordstart'),t.index('insert wordend')
        else:a,b = t.index('sel.first'),t.index('sel.last')
        value = t.get(a,b)
        if not value.strip() or '\n' in value:return 'break'
        n = len(mark)
        if t.get(f'{a} -{n}c',a)==mark and t.get(b,f'{b} +{n}c')==mark:
            self.replace(f'{a} -{n}c',f'{b} +{n}c',value)
        elif value.startswith(mark) and value.endswith(mark) and len(value)>2*n:
            self.replace(a,b,value[n:-n])
        else:
            self.replace(a,b,mark+value+mark)
        return 'break'

    def span(self,i):
        # A fenced code section moves as a unit.
        opening = None
        for k,(_,kind) in self.blocks.items():
            if kind!='```':continue
            if opening is None:opening=k
            else:
                if opening<=i<=k:return opening,k
                opening=None
        if opening and opening<=i:return opening,len(self.blocks)
        return i,i

    def code_block(self):
        t = self.text
        i = self.line()
        a,b = self.span(i)
        if a!=b:
            return self.replace(f'{a}.0',f'{b}.end',t.get(f'{a+1}.0',f'{b}.0').removesuffix('\n'))
        value = t.get(f'{i}.0',f'{i}.end')
        self.replace(f'{i}.0',f'{i}.end','```\n'+value+'\n```')
        t.mark_set('insert',f'{i+1}.end')

    def move(self,direction):
        a,b = self.span(self.line())
        if (direction<0 and a==1) or (direction>0 and b==len(self.blocks)):return 'break'
        return self.move_to(a,a-1 if direction<0 else b+1)

    def move_to(self,i,target):
        t = self.text
        a,b = self.span(i)
        if a<=target<=b:return 'break'
        c,d = self.span(target)
        if target<a:d=a-1
        else:c=b+1
        current = t.get(f'{a}.0',f'{b}.end')
        other = t.get(f'{c}.0',f'{d}.end')
        lines = [current,other] if target<a else [other,current]
        self.replace(f'{min(a,c)}.0',f'{max(b,d)}.end','\n'.join(lines))
        t.mark_set('insert',f'{c if target<a else a+d-c+1}.end')
        t.see('insert')
        return 'break'

    def duplicate(self):
        a,b = self.span(self.line())
        end = f'{b}.end'
        self.replace(end,end,'\n'+self.text.get(f'{a}.0',end))
        self.text.mark_set('insert',f'{b+b-a+1}.end')
        return 'break'

    def remove(self):
        a,b = self.span(self.line())
        return self.replace(f'{a}.0' if b<len(self.blocks) or a==1 else f'{a-1}.end',
                            f'{b+1}.0' if b<len(self.blocks) else f'{b}.end','')
