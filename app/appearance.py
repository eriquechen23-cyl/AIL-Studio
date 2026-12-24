"""Shared editor colors, themed controls, and appearance preference."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk

SURFACE = '#ffffff'
CANVAS = '#f4f7fa'
INK = '#19273b'
MUTED = '#52647a'
BORDER = '#e0e7ef'
ACCENT = '#08766c'
ACTION = '#006b60'
ON_ACTION = '#f5fffd'
HOVER = '#eaf1f6'
SELECTION = '#d9f2ed'
GROUP = '#e6f5f1'
GRID = '#d4dfe9'
EDGE = '#607790'
SHADOW = '#e7edf4'
START = '#134e49'
DANGER = '#a53448'
BLUE = '#3764af'

DARK = {
    SURFACE:'#172231', CANVAS:'#101925', INK:'#edf3fa', MUTED:'#afbed1',
    BORDER:'#324155', ACCENT:'#74ded0', ACTION:'#116a60', ON_ACTION:'#f7fffc',
    HOVER:'#243449', SELECTION:'#254a48', GROUP:'#1b3737', GRID:'#2e4055',
    EDGE:'#91abc6', SHADOW:'#0b131f', START:'#174e49', DANGER:'#ff9da9', BLUE:'#a0bfff',
}
settings = Path.home()/'.ail-studio'/'appearance.txt'
name = 'light'


def color(value):
    return DARK.get(value, value) if name == 'dark' else value


def load():
    global name
    try:
        name = 'dark' if settings.read_text(encoding='utf8').strip() == 'dark' else 'light'
    except (OSError, UnicodeError):
        name = 'light'


def save():
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(name+'\n', encoding='utf8')


def chrome(window):
    if sys.platform != 'win32':return
    import ctypes
    hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
    dark = ctypes.c_int(name == 'dark')
    ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(hwnd), 20,
                                              ctypes.byref(dark), ctypes.sizeof(dark))


def window(parent, background=SURFACE):
    top = tk.Toplevel(parent,bg=color(background))
    top.bind('<Map>',lambda event:chrome(top) if event.widget is top else None,add='+')
    return top


def configure(root):
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('AIL.Treeview', background=color(SURFACE), fieldbackground=color(SURFACE),
                    foreground=color(INK), borderwidth=0, relief='flat', rowheight=29)
    style.layout('AIL.Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
    style.map('AIL.Treeview', background=[('selected',color(SELECTION))],
              foreground=[('selected',color(INK))])
    style.configure('AIL.Treeview.Heading',background=color(CANVAS),foreground=color(MUTED),
                    bordercolor=color(CANVAS),lightcolor=color(CANVAS),darkcolor=color(CANVAS),
                    borderwidth=0,relief='flat',font=('Microsoft JhengHei UI',-13,'bold'))
    style.configure('Menu.Treeview', background=color(SURFACE),fieldbackground=color(SURFACE),
                    foreground=color(INK),borderwidth=0,relief='flat',rowheight=34,
                    font=('Microsoft JhengHei UI',-14))
    style.layout('Menu.Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
    style.map('Menu.Treeview',background=[('selected',color(SELECTION))],
              foreground=[('selected',color(INK))])
    style.configure('TCheckbutton',background=color(SURFACE),foreground=color(INK),
                    indicatorcolor=color(CANVAS),indicatorbackground=color(CANVAS),
                    font=('Microsoft JhengHei UI',-13))
    style.configure('Vertical.TScrollbar', background=color(BORDER), troughcolor=color(SURFACE),
                    bordercolor=color(SURFACE), lightcolor=color(BORDER), darkcolor=color(BORDER),
                    borderwidth=0, gripcount=0, width=8, relief='flat')
    style.layout('Vertical.TScrollbar',[('Vertical.Scrollbar.trough',{'sticky':'ns',
                        'children':[('Vertical.Scrollbar.thumb',{'unit':1,'sticky':'nswe'})]})])
    style.map('Vertical.TScrollbar',background=[('active',color(EDGE)),('!active',color(BORDER))],
              lightcolor=[('!disabled',color(BORDER))],darkcolor=[('!disabled',color(BORDER))])
    style.configure('TCombobox', background=color(HOVER), fieldbackground=color(CANVAS),
                    bordercolor=color(BORDER), foreground=color(INK), arrowcolor=color(ACCENT),
                    lightcolor=color(CANVAS), darkcolor=color(CANVAS), padding=5)
    style.map('TCombobox', fieldbackground=[('readonly',color(CANVAS))],
              selectbackground=[('readonly',color(CANVAS))], selectforeground=[('readonly',color(INK))])
    for option,value in [('background',SURFACE), ('foreground',INK),
                         ('selectBackground',SELECTION), ('selectForeground',INK)]:
        root.option_add('*TCombobox*Listbox.'+option,color(value))


def repaint(widget, previous):
    reverse = {value:key for key,value in DARK.items()} if previous == 'dark' else {}
    options = ('background','foreground','activebackground','activeforeground','insertbackground',
               'highlightbackground','highlightcolor','selectbackground','selectforeground','disabledforeground')
    changes = {}
    for key in set(widget.keys()).intersection(options):
        current = widget.cget(key)
        replacement = color(reverse.get(current,current))
        if replacement != current:changes[key] = replacement
    if changes:widget.configure(**changes)
    if isinstance(widget,(tk.Tk,tk.Toplevel)):chrome(widget)
    for child in widget.winfo_children():repaint(child, previous)
    if hasattr(widget,'refresh_palette'):widget.refresh_palette()


class Menu:
    """Compact in-app menu with scrolling and keyboard navigation."""
    def __init__(self, parent):
        self.parent = parent
        self.items = []
        self.window = None

    def add_command(self, *, label, command):
        self.items.append((label,command))

    def destroy(self):
        if self.window is not None and self.window.winfo_exists():
            self.window.destroy()
            if self.grab is not None and self.grab.winfo_exists():
                self.grab.grab_set()
            if self.focus is not None and self.focus.winfo_exists():self.focus.focus_set()

    def tk_popup(self, x, y):
        master = self.parent.winfo_toplevel()
        self.grab = master.grab_current()
        self.focus = master.focus_get()
        win = self.window = tk.Toplevel(master, bg=color(BORDER), takefocus=True)
        win.withdraw()
        win.overrideredirect(True)
        win.transient(master)
        body = tk.Frame(win,bg=color(SURFACE))
        body.pack(fill='both',expand=True,padx=1,pady=1)
        labels = [label for label,_ in self.items]
        if not labels:
            win.destroy()
            return
        actions = [command for _,command in self.items]
        rows=max(1,min(len(labels),17,(win.winfo_screenheight()-55)//34))
        items = ttk.Treeview(body,style='Menu.Treeview',show='tree',selectmode='browse',
                             cursor='hand2',height=rows)
        items.column('#0',width=min(540,max(195,22*max(map(len,labels))+24)),stretch=True)
        items.pack(side='left',fill='both',expand=True,padx=7,pady=6)
        if len(labels)>rows:
            scroll=ttk.Scrollbar(body,command=items.yview)
            scroll.pack(side='right',fill='y',padx=(0,4),pady=6)
            items.configure(yscrollcommand=scroll.set)
        for index,label in enumerate(labels):items.insert('','end',iid=str(index),text='  '+label)

        def choose(index):
            if not index:return
            self.destroy()
            actions[int(index)]()
            return 'break'

        def hover(event):
            index=items.identify_row(event.y)
            if index:
                items.selection_set(index)
                items.focus(index)

        def outside(event):
            if not (win.winfo_rootx()<=event.x_root<win.winfo_rootx()+win.winfo_width()
                    and win.winfo_rooty()<=event.y_root<win.winfo_rooty()+win.winfo_height()):
                self.destroy()
                return 'break'

        items.bind('<Motion>',hover)
        items.bind('<ButtonRelease-1>',lambda e:outside(e) or choose(items.identify_row(e.y)))
        items.bind('<Return>',lambda e:choose(items.focus()))
        items.focus('0')
        items.selection_set('0')
        win.bind('<Button-1>',outside)
        win.bind('<Escape>',lambda e:self.destroy())
        win.update_idletasks()
        width,height=win.winfo_reqwidth(),win.winfo_reqheight()
        x=max(0,min(x,win.winfo_screenwidth()-width-8))
        y=max(0,min(y,win.winfo_screenheight()-height-8))
        win.geometry(f'+{x}+{y}')
        win.deiconify()
        win.grab_set()
        items.focus_set()


class Dialogs:
    """Project prompts within the editor theme. File pickers remain OS dialogs."""
    def _show(self, title, message, choices, *, parent=None, default=None, entry=False):
        from language import tr
        parent = parent or tk._default_root
        previous = parent.grab_current()
        focus = parent.focus_get()
        win = tk.Toplevel(parent,bg=color(SURFACE))
        win.withdraw()
        win.transient(parent)
        win.title(title)
        win.resizable(False,False)
        tk.Label(win,text=title,font=('Microsoft JhengHei UI',-19,'bold'),
                 bg=color(SURFACE),fg=color(INK)).pack(anchor='w',padx=22,pady=(18,8))
        tk.Label(win,text=message,font=('Microsoft JhengHei UI',-14),wraplength=470,justify='left',
                 bg=color(SURFACE),fg=color(MUTED)).pack(anchor='w',padx=22,pady=(0,14))
        field=None
        if entry:
            field=tk.Entry(win,bg=color(CANVAS),fg=color(INK),font=('Microsoft JhengHei UI',-15),
                           insertbackground=color(INK),selectbackground=color(SELECTION),
                           selectforeground=color(INK),relief='flat',highlightthickness=1,
                           highlightbackground=color(BORDER),highlightcolor=color(ACCENT))
            field.pack(fill='x',padx=22,ipady=7)
        result=None

        def finish(value=None):
            nonlocal result
            result=field.get() if field is not None and value is True else value
            win.destroy()

        bar=tk.Frame(win,bg=color(CANVAS))
        bar.pack(fill='x',pady=(6,0))
        primary=None
        for text,value in reversed(choices):
            active=value is default
            btn=tk.Button(bar,text=tr(text),command=lambda v=value:finish(v),relief='flat',bd=0,
                          bg=color(ACTION if active else CANVAS),fg=color(ON_ACTION if active else INK),
                          activebackground=color(START if active else HOVER),
                          activeforeground=color(ON_ACTION if active else INK),
                          padx=15,pady=8,font=('Microsoft JhengHei UI',-14))
            btn.pack(side='right',padx=(0,8),pady=10)
            if active:primary=btn
        win.protocol('WM_DELETE_WINDOW',finish)
        win.bind('<Escape>',lambda e:finish())
        win.bind('<Return>',lambda e:e.widget.invoke() if isinstance(e.widget,tk.Button) else finish(default))
        win.update_idletasks()
        win.geometry(f'+{max(0,parent.winfo_rootx()+(parent.winfo_width()-win.winfo_reqwidth())//2)}'
                     f'+{max(0,parent.winfo_rooty()+(parent.winfo_height()-win.winfo_reqheight())//2)}')
        win.deiconify()
        chrome(win)
        win.grab_set()
        (field or primary or win).focus_set()
        win.wait_window()
        if previous is not None and previous.winfo_exists():previous.grab_set()
        if focus is not None and focus.winfo_exists():focus.focus_set()
        return result

    def showinfo(self,title,message,**options):
        return self._show(title,message,[('確定',True)],default=True,**options)

    showerror=showwarning=showinfo

    def askstring(self,title,message,**options):
        return self._show(title,message,[('取消',None),('確定',True)],default=True,entry=True,**options)

    def askyesnocancel(self,title,message,**options):
        return self._show(title,message,[('取消',None),('否',False),('是',True)],default=True,**options)

    def askyesno(self,title,message,default='yes',**options):
        return bool(self._show(title,message,[('否',False),('是',True)],default=default!='no',**options))

    def askokcancel(self,title,message,**options):
        return bool(self._show(title,message,[('取消',None),('確定',True)],default=True,**options))
