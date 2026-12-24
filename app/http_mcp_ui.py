"""Tkinter controls for HTTP MCP configuration and server status."""
from dataclasses import asdict
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, ttk

import appearance as ui
import http_mcp
from language import tr


def open_settings(studio):
    previous=studio.http_window
    if previous is not None and previous.winfo_exists():
        previous.lift()
        return
    service=studio.http_service
    win=studio.http_window=ui.window(studio.r)
    win.title('AIL Studio · HTTP MCP')
    win.transient(studio.r)
    win.geometry('710x660')
    win.minsize(630,625)
    variables={key:(tk.BooleanVar(win,value) if isinstance(value,bool) else tk.StringVar(win,value))
               for key,value in asdict(studio.http_settings).items()}

    title=tk.Label(win,text=tr('HTTP MCP 伺服器'),bg=ui.color(ui.SURFACE),fg=ui.color(ui.INK),
                   font=('Microsoft JhengHei UI',-20,'bold'))
    title.pack(anchor='w',padx=18,pady=(15,5))
    flags=tk.Frame(win,bg=ui.color(ui.SURFACE))
    flags.pack(fill='x',padx=16,pady=(0,7))
    for key,text in [('enabled','啟用 HTTP MCP 伺服器'),('auto_start','自動啟動'),('allow_remote','允許遠端連線')]:
        ttk.Checkbutton(flags,text=tr(text),variable=variables[key]).pack(side='left',padx=(0,12))

    def form(parent):
        panel=tk.Frame(parent,bg=ui.color(ui.SURFACE))
        panel.columnconfigure(1,weight=1)
        panel.pack(fill='x',padx=18)
        return panel

    def field(panel,line,key,text,*,picker=None,secret=False,command=None,command_text=None):
        tk.Label(panel,text=tr(text),bg=ui.color(ui.SURFACE),fg=ui.color(ui.INK),
                 font=('Microsoft JhengHei UI',-13)).grid(row=line,column=0,sticky='w',padx=(0,9),pady=5)
        if picker is not None:
            widget=ttk.Combobox(panel,textvariable=variables[key],values=picker,state='readonly')
        else:
            widget=tk.Entry(panel,textvariable=variables[key],relief='flat',bg=ui.color(ui.CANVAS),
                            fg=ui.color(ui.INK),insertbackground=ui.color(ui.INK),
                            highlightthickness=1,highlightbackground=ui.color(ui.BORDER),
                            highlightcolor=ui.color(ui.ACCENT),show='•' if secret else '',
                            font=('Microsoft JhengHei UI',-14))
        widget.grid(row=line,column=1,sticky='ew',pady=4,ipady=4)
        if command:control(panel,command_text,command).grid(row=line,column=2,padx=(8,0))

    def control(parent,text,fn,primary=False):
        return tk.Button(parent,text=tr(text),command=fn,cursor='hand2',relief='flat',borderwidth=0,
                         bg=ui.color(ui.ACTION if primary else ui.CANVAS),
                         fg=ui.color(ui.ON_ACTION if primary else ui.ACCENT),
                         activebackground=ui.color(ui.HOVER),activeforeground=ui.color(ui.INK),
                         disabledforeground=ui.color(ui.MUTED),
                         font=('Microsoft JhengHei UI',-13,'bold'),padx=11,pady=6)

    panel=form(win)
    try:addresses=http_mcp.local_addresses()
    except (ImportError,OSError):addresses=['127.0.0.1','::1']
    if variables['host'].get() not in addresses:addresses.append(variables['host'].get())
    field(panel,0,'host','監聽 IP',picker=addresses)
    field(panel,1,'port','Port')
    field(panel,2,'endpoint','端點')
    field(panel,3,'token','Bearer Token',secret=True,
          command=lambda:variables['token'].set(http_mcp.new_token()),command_text='產生 API 金鑰')
    field(panel,4,'allowlist','來源 IP 白名單')
    tk.Label(panel,text=tr('白名單可填 IP 或 CIDR，以逗號分隔。留空表示不限制來源 IP。'),
             bg=ui.color(ui.SURFACE),fg=ui.color(ui.MUTED)).grid(row=5,column=1,columnspan=2,sticky='w')

    def copy_token():
        token=variables['token'].get()
        if not token:return
        win.clipboard_clear()
        win.clipboard_append(token)
        feedback.config(text=tr('已複製金鑰'),fg=ui.color(ui.ACCENT))

    control(panel,'複製金鑰',copy_token).grid(row=6,column=2,padx=(8,0),sticky='e')

    def get_settings():
        settings={key:var.get() for key,var in variables.items()}
        try:settings['port']=int(settings['port'])
        except ValueError:raise ValueError('Port 必須介於 1 至 65535。') from None
        for key in ('host','endpoint','public_url','canvas','source','certificate','private_key'):
            settings[key]=settings[key].strip()
        return http_mcp.HTTPSettings(**settings).checked()

    def store():
        settings=get_settings()
        if settings.enabled:settings.validate_files()
        http_mcp.save(settings)
        studio.http_settings=settings
        if not settings.enabled:studio.stop_http()
        feedback.config(text=tr('設定已儲存'),fg=ui.color(ui.ACCENT))
        return settings

    def guarded(action):
        def invoke():
            try:action()
            except (OSError,ValueError) as ex:
                feedback.config(text=tr(str(ex)),fg=ui.color(ui.DANGER))
        return invoke

    def start(restart=False):
        settings=store()
        if restart:studio.restart_http(settings)
        else:service.start(settings)

    def copy_endpoint():
        settings=service.settings if service.status[0]=='執行中' else get_settings()
        win.clipboard_clear()
        win.clipboard_append(settings.url)
        feedback.config(text=tr('已複製'),fg=ui.color(ui.ACCENT))

    def advanced():
        detail=ui.window(win)
        detail.title(tr('HTTPS 與檔案範圍'))
        detail.transient(win)
        detail.geometry('670x345')
        sub=form(detail)

        def choose(key,directory=False):
            value=(filedialog.askdirectory(parent=detail,mustexist=True) if directory
                   else filedialog.askopenfilename(parent=detail))
            if value:variables[key].set(value)

        field(sub,0,'public_url','公開 HTTPS 網址')
        for line,key,title in [(1,'certificate','TLS 憑證 PEM'),(2,'private_key','TLS 私鑰 PEM'),
                               (3,'canvas','另分享 .ail 畫布'),(4,'source','允許掃描的原始碼目錄')]:
            field(sub,line,key,title,command=lambda k=key:choose(k,k=='source'),command_text='瀏覽')
        if studio.path and Path(studio.path).is_file():
            control(sub,'分享目前畫布',lambda:variables['canvas'].set(str(Path(studio.path).resolve()))).grid(
                row=5,column=1,sticky='w',pady=5)
        tk.Label(detail,text=tr('使用反向代理時，請在代理上限制真實用戶端 IP。'),
                 bg=ui.color(ui.SURFACE),fg=ui.color(ui.MUTED)).pack(anchor='w',padx=18,pady=4)
        control(detail,'完成',detail.destroy,True).pack(side='right',padx=18,pady=8)
        grabbed=win.grab_current()
        detail.grab_set()
        detail.wait_window()
        if grabbed and grabbed.winfo_exists():grabbed.grab_set()

    buttons=tk.Frame(win,bg=ui.color(ui.SURFACE))
    buttons.pack(fill='x',padx=18,pady=(10,5))
    controls=[]
    for text,action in [('啟動',start),('停止',studio.stop_http),('重新啟動',lambda:start(True)),
                        ('複製端點',copy_endpoint),('儲存設定',store),('HTTPS 與檔案範圍',advanced)]:
        btn=control(buttons,text,guarded(action),text=='啟動')
        btn.pack(side='left',padx=(0,6))
        controls.append(btn)

    status=tk.Label(win,anchor='w',bg=ui.color(ui.SURFACE),fg=ui.color(ui.INK),
                    font=('Microsoft JhengHei UI',-14,'bold'),wraplength=640,justify='left')
    status.pack(fill='x',padx=18)
    feedback=tk.Label(win,anchor='w',bg=ui.color(ui.SURFACE),fg=ui.color(ui.ACCENT),wraplength=640,justify='left')
    feedback.pack(fill='x',padx=18)
    tk.Label(win,text=tr('連線日誌'),bg=ui.color(ui.SURFACE),fg=ui.color(ui.INK),
             font=('Microsoft JhengHei UI',-14,'bold')).pack(anchor='w',padx=18,pady=(7,2))
    logs=tk.Text(win,height=6,wrap='none',relief='flat',bg=ui.color(ui.CANVAS),fg=ui.color(ui.INK),
                 padx=8,pady=6,font=('Consolas',-13),state='disabled')
    logs.pack(fill='both',expand=True,padx=18,pady=(0,14))
    last_logs=()
    timer=None

    def poll():
        nonlocal last_logs,timer
        current,error=service.status
        detail=' · '+tr(error[0])+(' '+error[1] if error[1] else '') if error else ''
        if current=='執行中':detail=' · '+service.settings.url
        status.config(text=tr('伺服器狀態')+'  '+tr(current)+detail,
                      fg=ui.color(ui.DANGER if error else ui.INK))
        busy=current in ('正在啟動','執行中','正在停止')
        controls[0].config(state='disabled' if busy else 'normal')
        controls[1].config(state='normal' if busy and current!='正在停止' else 'disabled')
        controls[2].config(state='normal' if current=='執行中' else 'disabled')
        entries=service.logs()
        if entries!=last_logs:
            last_logs=entries
            logs.config(state='normal')
            logs.delete('1.0','end')
            logs.insert('1.0','\n'.join(entries))
            logs.see('end')
            logs.config(state='disabled')
        timer=win.after(250,poll)

    def close():
        if timer is not None:win.after_cancel(timer)
        win.destroy()
    win.protocol('WM_DELETE_WINDOW',close)
    poll()
