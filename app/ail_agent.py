"""Shared CLI and MCP project generator. No model or network required."""
import json
import sys
from graphlib import TopologicalSorter
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from studio import check_folders, dependencies, ensure_dirs, export_pages, folder, md_ids, project, level_graph

ROOT = (Path.home() / 'AIL-Studio' / 'projects' if getattr(sys, 'frozen', False)
        else Path(__file__).resolve().parents[1] / 'projects')


def build(plan):
    name = plan['project']
    if not isinstance(name, str) or '/' in name:
        raise ValueError('Invalid project name')
    check_folders({'folders': [name]})
    nodes = plan['nodes']
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 120:
        raise ValueError('Expected 1–120 nodes')
    d = project(name)
    d.update(summary=plan.get('summary', ''), folders=[], node_dirs={})
    for node in nodes:
        title = node['title'].strip()
        if not title or title.upper() == 'START' or title in d['entities'] or not title.isprintable():
            raise ValueError(f'Invalid or duplicate title: {title}')
        d['entities'][title] = [0, 0, node['description'], '']
        path = node.get('folder', '')
        if path:
            parts = path.split('/')
            for i in range(1, len(parts)+1):
                parent = '/'.join(parts[:i])
                if parent not in d['folders']:
                    d['folders'].append(parent)
            d['node_dirs'][title] = path
        waits = node.get('after', [])
        if not isinstance(waits, list) or not all(isinstance(v, str) for v in waits):
            raise ValueError('after must be a list of titles')
        for prev in dict.fromkeys(waits or ['START']):
            d['relations'].append([prev, '開始' if prev == 'START' else '完成', title])
    deps = dependencies(d)
    depth, columns = {}, {}
    for key in TopologicalSorter(deps).static_order():
        depth[key] = 1 + max((depth[p] for p in deps[key]), default=-1)
        columns.setdefault(depth[key], []).append(key)
    height = max(map(len, columns.values()))
    if len(columns) > 16 or height > 31:
        raise ValueError('Split the plan into smaller workflows (16 columns, 31 rows max)')
    for col, keys in columns.items():
        for row, key in enumerate(keys):
            d['entities'][key][:2] = [40+320*col, 40+80*(height-len(keys))+160*row]
    md_ids(d)
    return d


def generate(plan, create=False, root=ROOT):
    d = build(plan)
    name = d['project']
    target = root / name
    filename = name + '.ail'
    result = dict(canvas=str(target/filename), folders=d['folders'],
                  dependencies=dependencies(d), overview=level_graph(d), created=False)
    if create:
        ensure_dirs({}, root)
        if target.exists() or target.is_symlink():
            raise FileExistsError(str(target))
        with TemporaryDirectory(dir=root) as tmp:
            canvas = Path(tmp)/filename
            canvas.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf8')
            export_pages(d, folder(canvas))
            copytree(tmp, target)
        result['created'] = True
    return result


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('plan', type=Path)
    parser.add_argument('--create', action='store_true')
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding='utf8')
    print(json.dumps(generate(json.loads(args.plan.read_text(encoding='utf-8-sig')),
                              args.create), ensure_ascii=False, indent=2))
