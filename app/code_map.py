"""Static code maps. Never import or execute the scanned project."""
import ast
import hashlib
import json
import os
from pathlib import Path
import posixpath
import re
from copy import deepcopy

import live_project as live

JS = ('.js', '.jsx', '.mjs', '.cjs', '.ts', '.tsx')
SKIP = {'build', 'dist', 'node_modules', 'venv', '__pycache__', 'coverage',
        'site-packages', 'vendor', 'target', 'out', 'bower_components'}
FORMAT = 1


def linked(p):
    return p.is_symlink() or getattr(p.lstat(), 'st_file_attributes', 0) & 1024


def sources(root):
    def fail(error):
        raise error
    for base, dirs, files in os.walk(root, onerror=fail):
        dirs[:] = sorted(n for n in dirs if not n.startswith('.') and not n.endswith('.spec')
                         and n.lower() not in SKIP and not linked(Path(base)/n))
        for n in sorted(files):
            path = Path(base)/n
            if (not n.startswith('.') and not n.endswith(('.min.js', '.d.ts'))
                    and path.suffix in ('.py', *JS) and not linked(path) and path.is_file()):
                if path.stat().st_size > 2_000_000:
                    raise ValueError(f'{n} > 2 MB，請改選較小的原始碼目錄')
                yield path.relative_to(root).as_posix(), path.read_bytes()


def python_facts(rel, raw):
    tree = ast.parse(raw, filename=rel)
    imports, symbols = set(), []
    package = rel.split('/')[:-1]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(a.name for a in node.names)
        if isinstance(node, ast.ImportFrom):
            base = package[:len(package)-node.level+1] if node.level else []
            module = '.'.join([*base, *([node.module] if node.module else [])])
            if module:
                imports.add(module)
            imports.update('.'.join(filter(None, (module, a.name))) for a in node.names)
    def collect(body, prefix=''):
        for node in body:
            if isinstance(node, ast.ClassDef):
                symbols.append([node.lineno, 'class '+node.name])
                collect(node.body, node.name+'.')
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                args = node.args
                names = [a.arg for a in args.posonlyargs + args.args if a.arg not in ('self','cls')]
                if args.vararg:
                    names.append('*'+args.vararg.arg)
                names.extend(a.arg for a in args.kwonlyargs)
                if args.kwarg:
                    names.append('**'+args.kwarg.arg)
                kind = 'async ' if isinstance(node, ast.AsyncFunctionDef) else ''
                if any(isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute)
                       and x.func.attr=='tool' for x in node.decorator_list):
                    kind = 'MCP · '+kind
                symbols.append([node.lineno, kind+prefix+node.name+'('+', '.join(names)+')'])
    collect(tree.body)
    entry = any(isinstance(n,ast.If) and isinstance(n.test,ast.Compare)
                and ast.unparse(n.test)=="__name__ == '__main__'" for n in tree.body)
    return dict(imports=sorted(imports), symbols=symbols, entry=entry,
                doc=(ast.get_docstring(tree) or '').split('\n')[0][:240])


def js_facts(raw):
    text = raw.decode('utf-8-sig')
    paths = re.findall(r"""(?:\bfrom\s*|\bimport\s*(?:\(\s*)?|\brequire\s*\(\s*)['"](\.[^'"]+)['"]""",text)
    symbols = []
    for i,line in enumerate(text.splitlines(),1):
        m = re.match(r'^\s*export\s+(?:default\s+)?(?:async\s+)?(function|class|const|let|interface|type|enum)\s+([\w$]+)',line)
        if m:
            symbols.append([i,m[1]+' '+m[2]])
    return dict(imports=sorted(set(paths)), symbols=symbols, entry=False, doc='')


def resolve(files):
    modules = {}
    for rel in files:
        if rel.endswith('.py'):
            name = rel[:-3].replace('/','.')
            modules[name.removesuffix('.__init__')] = rel
            if name.startswith('src.'):
                modules.setdefault(name[4:],rel)
    for rel,info in files.items():
        refs = set()
        for name in info['imports']:
            if rel.endswith('.py'):
                if name in modules:
                    refs.add(modules[name])
            else:
                base = posixpath.normpath(posixpath.join(posixpath.dirname(rel),name))
                candidates = [base]+[base+s for s in JS]+[base+'/index'+s for s in JS]
                if base.endswith('.js'):
                    candidates.extend([base[:-3]+s for s in ('.ts','.tsx')])
                refs.update(next(([p] for p in candidates if p in files),[]))
        info['refs'] = sorted(refs-{rel})


def category(rel,info):
    name = Path(rel).name
    if name.startswith('test_') or 'tests' in rel.split('/') or '.test.' in name:
        return '測試'
    if name.startswith('record_') or rel.startswith('examples/'):
        return '範例與工具'
    return '程式入口' if info['entry'] else '模組'


def scan(root, previous):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    files, changed = {}, []
    for rel, raw in sources(root):
        if len(files)>=400:
            raise ValueError('超過 400 個原始碼檔案，請改選子目錄')
        digest = hashlib.sha256(raw).hexdigest()
        old = previous.get(rel,{})
        if old.get('hash')==digest and old.get('format')==FORMAT:
            files[rel]=deepcopy(old)
        else:
            info = python_facts(rel,raw) if rel.endswith('.py') else js_facts(raw)
            info.update(hash=digest,format=FORMAT,lines=len(raw.splitlines()))
            files[rel]=info
            changed.append(rel)
    if not files:
        raise ValueError('沒有找到 Python 或 JavaScript / TypeScript 原始碼，未更新畫布')
    resolve(files)
    return files, changed


def sync_map(root, existing=None):
    from studio import project, md_ids, validate
    root = Path(root).resolve(strict=True)
    d = deepcopy(existing) if existing else project(root.name+' · 程式架構')
    if existing and 'code_map' not in existing:
        raise ValueError('請另建程式架構畫布，不可覆蓋一般流程')
    if not existing:
        d.update(code_map={'root':root.name,'files':{}}, folders=[], node_dirs={},
                 summary='箭頭由引用端指向被引用的模組。依據靜態原始碼分析，未執行受分析的程式。')
        d['entities']['START'][:2]=[30,30]
    state = d['code_map']
    if state['root'] != root.name:
        raise ValueError('請選擇原始專案目錄 '+state['root'])
    old = state['files']
    active, changed = scan(root,old)
    ids = md_ids(d)
    titles = {v:k for k,v in ids.items()}
    retired = sorted(k for k in old if k not in active and not old[k].get('missing'))
    # Match only unambiguous byte-identical renames. All other missing modules
    # stay visible so no manual annotation or layout disappears.
    for rel,info in active.items():
        if rel not in old:
            matches=[k for k in retired if old[k]['hash']==info['hash']]
            if len(matches)==1 and sum(x['hash']==info['hash'] for x in active.values())==1:
                old[rel]=old.pop(matches[0])
                retired.remove(matches[0])
        info['id']=old.get(rel,{}).get('id')
        if 'agent' in old.get(rel,{}):
            info['agent']=old[rel]['agent']
        info.pop('missing',None)
    occupied = [v[:2] for v in d['entities'].values()]
    for rel,info in sorted(active.items(),key=lambda item:(-len(item[1]['refs']), item[0])):
        if info['id'] in titles:
            continue
        group = category(rel,info)
        col = {'測試':0,'範例與工具':1,'程式入口':2,'模組':3}[group]
        title = Path(rel).name
        if title in d['entities']:
            title=rel
        base=title
        i=2
        while title in d['entities']:
            title=f'{base} ({i})'
            i+=1
        cols=[col]+[c for c in range(15) if c!=col]
        xy=next(([30+335*c,30+165*r] for c in cols for r in range(30)
                 if all(abs(x-30-335*c)>230 or abs(y-30-165*r)>125 for x,y in occupied)),None)
        if xy is None:
            raise ValueError('畫布已滿，請改選較小的子專案')
        occupied.append(xy)
        d['entities'][title]=xy+['','']
        if group not in d['folders']:
            d['folders'].append(group)
        d['node_dirs'][title]=group
        info['id']=md_ids(d)[title]
    for rel in old.keys()-active.keys():
        active[rel]=dict(old[rel],missing=True,refs=[])
    state['files']=active
    return validate(d),dict(analyzed=changed, removed=retired,
                            modules=sum(not f.get('missing') for f in active.values()),
                            imports=sum(len(f['refs']) for f in active.values()))


def mapped(d):
    by_id={v:k for k,v in d['file_ids'].items()}
    return {p:by_id[f['id']] for p,f in d['code_map']['files'].items() if f['id'] in by_id}


def edges(d):
    labels=mapped(d)
    return [(labels[p],'引用',labels[q]) for p,f in d['code_map']['files'].items()
            for q in f['refs'] if p in labels and q in labels]


def details(rel,info):
    if info.get('missing'):
        return '來源已移除，保留舊版分析與人工說明。\n\n'+details(rel,dict(info,missing=False))
    lines=[f"來源 `{rel}` · {info['lines']} 行 · {info['hash'][:12]}"]
    agent=info.get('agent')
    if agent:
        lines.append('## Agent 技術解讀'+('（原始碼已變更，待複核）' if agent['hash']!=info['hash'] else ''))
        lines.append(agent['text'])
    if info['doc']:lines.append(info['doc'])
    if info['entry']:lines.append('可直接執行的 Python 入口')
    if not rel.endswith('.py'):lines.append('JavaScript / TypeScript 靜態文字比對，僅列出可識別的匯出與相對匯入。')
    if info['symbols']:
        lines+=['## 類別與介面','\n'.join(f'- L{n}  `{name}`' for n,name in info['symbols'])]
    return '\n\n'.join(lines)


def node_facts(d,k):
    if 'code_map' not in d:return ''
    for rel,title in mapped(d).items():
        if title==k:return details(rel,d['code_map']['files'][rel])
    return ''


def diagram(d):
    labels=mapped(d)
    ids=d['file_ids']
    def key(k):return 'm'+ids[k][5:]
    rows=['```mermaid','flowchart LR']
    for rel,k in sorted(labels.items()):
        if d['code_map']['files'][rel].get('missing'):continue
        title=re.sub(r'[^\w./ -]','_',k)
        rows.append(f'  {key(k)}["{title}"]')
    rows.extend(f'  {key(a)} --> {key(b)}' for a,_,b in edges(d))
    return '\n'.join(rows+['```'])


def import_code(root,canvas,expected=None,preview=False):
    """Create once or refresh only an existing, revision-matched code map."""
    from studio import validate, export_pages, folder
    canvas=Path(canvas)
    if canvas.suffix.lower()!='.ail' or canvas.is_symlink():
        raise ValueError('Expected .ail')
    if live.current(canvas)!=expected:
        raise ValueError('檔案已存在或已變更，請先讀取最新版本')
    existing=validate(json.loads(canvas.read_bytes())) if expected is not None else None
    if existing is None and folder(canvas).exists():
        raise FileExistsError(str(folder(canvas)))
    d,result=sync_map(root,existing)
    result.update(canvas=str(canvas),preview=preview,revision=expected,pages_updated=0)
    if not preview:
        canvas.parent.mkdir(parents=True,exist_ok=True)
        with live.writing(canvas,expected):
            _,result['pages_updated']=export_pages(d,folder(canvas))
            if existing!=d:
                result['revision']=live.write_canvas(canvas,d,expected)
    return d,result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('canvas',type=Path)
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--preview',action='store_true')
    a=parser.parse_args()
    if a.refresh and not a.canvas.exists():parser.error('Missing canvas')
    _,report=import_code(a.source,a.canvas,live.current(a.canvas) if a.refresh else None,a.preview)
    print(json.dumps(report,ensure_ascii=False,indent=2))
