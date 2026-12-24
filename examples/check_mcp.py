"""Exercise the source or packaged server against a disposable project directory."""
import asyncio
from check_feedback import check_feedback
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from studio import Studio, tk, unpack_md


async def check_live(client,canvas):
    async def call(name,**args):
        reply=await client.call_tool(name,args)
        assert not reply.isError,reply.content
        return json.loads(reply.content[0].text)
    path=str(canvas)
    # Windows may hand the client an 8.3 temp path and the server its long form.
    listed=(await call('list_ail'))['canvases']
    assert any(canvas.samefile(candidate) for candidate in listed), (canvas,listed)
    info=await call('read_ail',canvas=path)
    overview=await call('browse_ail',canvas=path)
    assert overview['level']==0 and '庫存服務' not in str(overview)
    assert any(e['source']=='folder:開發' and e['target']=='folder:測試' and e['count']==2 for e in overview['edges'])
    branch=await call('browse_ail',canvas=path,folder='開發')
    assert branch['level']==1 and len(branch['folders'])==2
    leaf=await call('browse_ail',canvas=path,folder='開發/後端')
    assert leaf['nodes']==['庫存服務'] and leaf['parent']=='開發'
    detail=await call('browse_ail',canvas=path,folder='開發/後端',title='庫存服務')
    assert detail['description'] and len(detail['relations'])==2 and detail['revision']==info['revision']
    assert (await client.call_tool('browse_ail',dict(canvas=path,folder='未知'))).isError
    root=tk.Tk()
    try:
        app=Studio(root)
        app.change(info['document'],path)
        assert '開發' in app.cards and '庫存服務' not in app.visible
        from types import SimpleNamespace
        app.zoom(1.1)
        app.ox+=17
        app.draw()
        overview_camera=(app.z,app.ox,app.oy)
        branch_camera=None
        for name in ['開發','開發/後端']:
            x,y,_=app.cards[name]
            point=SimpleNamespace(x=app.ox+(x+50)*app.z,y=app.oy+(y+50)*app.z)
            previous=app.scope
            app.press(point)
            assert app.scope==previous and app.sel==('folder',name)
            assert 'level_description' in app.inputs
            app.open_canvas_node(point)
            root.update()
            if name=='開發':
                app.zoom(1.2)
                app.oy+=12
                app.draw()
                branch_camera=(app.z,app.ox,app.oy)
        assert list(app.visible)==['庫存服務']
        app.breadcrumb_buttons['開發'].invoke()
        assert app.scope=='開發' and (app.z,app.ox,app.oy)==branch_camera
        app.breadcrumb_buttons[''].invoke()
        assert app.scope=='' and (app.z,app.ox,app.oy)==overview_camera
        trace=('trace',('folder:開發','folder:測試','relation'))
        line=next(item for item,selection in app.edges.items()
                  if selection==trace and app.c.type(item)=='line')
        coordinates=app.c.coords(line)
        segments=list(zip(zip(coordinates[::2],coordinates[1::2]),zip(coordinates[2::2],coordinates[3::2])))
        (x,y),(u,v)=max(segments,key=lambda pair:abs(pair[0][0]-pair[1][0])+abs(pair[0][1]-pair[1][1]))
        app.press(SimpleNamespace(x=(x+u)/2,y=(y+v)/2))
        root.update()
        assert app.sel==trace and len(app.trace_links[trace[1]])==2
        from tkinter import ttk
        tree=next(widget for panel in app.side.winfo_children() for widget in panel.winfo_children()
                  if isinstance(widget,ttk.Treeview))
        source=tree.get_children(tree.get_children()[0])[0]
        assert '庫存服務' in tree.item(source,'text')
        x,y,w,h=tree.bbox(source)
        tree.event_generate('<ButtonRelease-1>',x=x+w//2,y=y+h//2)
        root.update()
        assert app.scope=='開發/後端' and app.sel==('node','庫存服務')
        app.breadcrumb_buttons[''].invoke()
        assert (app.z,app.ox,app.oy)==overview_camera
        app.navigate(None)
        assert len(app.visible)==len(app.d['entities'])
        app.navigate('開發/後端')
        app.sel=('node','庫存服務')
        app.refresh()
        root.update()
        ident=app.d['file_ids']['庫存服務']
        old=canvas.with_suffix('.spec')/'開發/後端'/(ident+'.md')
        with old.open('a',encoding='utf8') as out:out.write('保留筆記')
        args=dict(canvas=path,expected_revision=detail['revision'],changes=[
            dict(action='edit',title='庫存服務',rename='庫存 API',folder='後端',description='## 查詢庫存'),
            dict(action='add',title='稽核',after=['庫存 API']),
            dict(action='edit',title='整合驗收',after=['稽核','商品清單'])])
        args['folder_descriptions']={'開發':'前端、後端與串接工作。'}
        await call('update_ail',preview=True,**args)
        assert not (await call('browse_ail',canvas=path,folder='開發'))['description']
        assert old.is_file() and '稽核' not in canvas.read_text(encoding='utf8')
        result=await call('update_ail',**args)
        assert (await call('browse_ail',canvas=path,folder='開發'))['description']=='前端、後端與串接工作。'
        conflict = await client.call_tool('update_ail',args)
        assert conflict.isError and 'read_ail' in conflict.structuredContent['reflection']['suggestion']
        await asyncio.sleep(.8)
        root.update()
        assert app.sel==('node','庫存 API') and app.blocks.value()=='## 查詢庫存'
        assert app.tree.parent(ident)=='f後端' and '稽核' in app.d['entities']
        assert unpack_md(canvas.with_suffix('.spec')/'後端'/(ident+'.md'))[1]=='保留筆記'
        app.blocks.text.insert('end','本機草稿')
        args.update(expected_revision=result['revision'],changes=[dict(action='edit',title='庫存 API',description='外部變更')])
        await call('update_ail',**args)
        await asyncio.sleep(.8)
        root.update()
        assert app.blocks.value().endswith('本機草稿') and app.local_changes()
        from unittest.mock import patch
        with patch('studio.msg.showerror') as error:
            assert not app.save() and error.called
        with patch('studio.msg.askyesno',return_value=True):
            app.reload_external()
        assert app.blocks.value()=='外部變更'
        print('Live sync, stable IDs, notes, stale revisions and conflict handling OK')
    finally:root.destroy()


async def main(root):
    here = Path(__file__).resolve().parent
    plan = json.loads((here/'agent-plan.json').read_text(encoding='utf8'))
    if len(sys.argv)>1:
        cmd = str(Path(sys.argv[1]).resolve(strict=True))
        args = ['--mcp']
        env = {'PATH': str(Path(os.environ['SystemRoot'])/'System32')}
    else:
        cmd, args, env = sys.executable, [str(here.parent/'app'/'studio.py'),'--mcp'], None
    shared=root.parent/'額外分享.ail'
    private=root.parent/'未分享.ail'
    for p in [shared,private]:
        p.write_bytes((here/'industry.ail').read_bytes())
    src=root.parent/'source'
    src.mkdir()
    module=src/'service.py'
    module.write_text('def serve():pass')
    params = StdioServerParameters(command=cmd, args=args+['--projects',str(root),'--canvas',str(shared),'--source',str(src)],env=env,cwd=str(root.parent))
    async with stdio_client(params) as pipes:
        async with ClientSession(*pipes) as client:
            await client.initialize()
            await check_feedback(client)
            assert (await client.call_tool('read_ail',dict(canvas=str(private)))).isError
            assert not (await client.call_tool('read_ail',dict(canvas=str(shared)))).isError
            async def run_tool(name,**kw):
                reply=await client.call_tool(name,kw)
                assert not reply.isError,reply.content
                return json.loads(reply.content[0].text)
            assert (await run_tool('import_code_project',project='map'))['preview']
            first=await run_tool('import_code_project',project='map',preview=False)
            edit=await run_tool('update_ail',canvas=first['canvas'],expected_revision=first['revision'],
                                changes=[dict(action='edit',title='service.py',insight='API',description='保留文字')])
            module.write_text('def updated():pass')
            refreshed=await run_tool('import_code_project',project='map',expected_revision=edit['revision'],preview=False)
            assert refreshed['analyzed']==['service.py']
            doc=(await run_tool('read_ail',canvas=first['canvas']))['document']
            assert doc['entities']['service.py'][2]=='保留文字'
            assert doc['code_map']['files']['service.py']['agent']['text']=='API'
            assert 'plan_ail' in [tool.name for tool in (await client.list_tools()).tools]
            for create in (False, True):
                result = await client.call_tool('plan_ail', dict(plan, create=create))
                assert not result.isError, result.content
                data = json.loads(result.content[0].text)
                assert data['created'] == create
                assert data['reflection']['state']['mode'] == ('write' if create else 'preview')
                canvas = Path(data['canvas'])
                assert canvas.parent.parent == root and canvas.exists() == create
                print(data['canvas'], create)
            assert json.loads(canvas.read_text(encoding='utf8'))['project'] == plan['project']
            assert (canvas.with_suffix('.spec')/'INDEX.md').is_file()
            assert (await client.call_tool('plan_ail', dict(plan,create=True))).isError
            await check_live(client,canvas)
    assert canvas.is_file()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        asyncio.run(asyncio.wait_for(main(Path(tmp)/'AIL 專案'),timeout=60))
