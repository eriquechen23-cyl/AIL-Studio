"""A self-contained, read-only architecture viewer."""
import json

from overview import arrange

CARD_WIDTH, CARD_HEIGHT = 230, 92


def layout(view):
    vertices = {'folder:'+f['path']: f for f in view['folders']}
    vertices.update({'node:'+title: {'title': title} for title in view['nodes']})
    edges = view['edges']
    positions, routes = arrange(vertices, [(e['source'], e['target']) for e in edges],
                                CARD_WIDTH, CARD_HEIGHT)
    cards = [{'key': key, **vertex, 'x': positions[key][0], 'y': positions[key][1]}
             for key, vertex in vertices.items()]
    return {
        'cards': cards,
        'edges': [dict(edge, points=route) for edge, route in zip(edges, routes)],
        'description': view['description'],
    }


def render(data):
    # The HTML parser treats script closing tags specially even in JSON data blocks.
    payload = json.dumps(data, ensure_ascii=False).replace('<', '\\u003c')
    return TEMPLATE.replace('/*PROJECT_DATA*/', payload)


TEMPLATE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AIL Studio</title>
<style>
:root{color-scheme:light dark;--paper:#fff;--canvas:#f4f8fb;--ink:#19273b;--muted:#52647a;
  --line:#d8e3ee;--accent:#08766c;--group:#e5f5f0;--edge:#69839a;--dot:#d4dfe9}
@media(prefers-color-scheme:dark){:root{--paper:#172231;--canvas:#101925;--ink:#edf3fa;
  --muted:#afbed1;--line:#324155;--accent:#74ded0;--group:#1b3737;--edge:#91abc6;--dot:#2e4055}}
*{box-sizing:border-box}
body{margin:0;background:var(--canvas);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
header{padding:18px clamp(16px,4vw,52px);background:var(--paper);border-bottom:1px solid var(--line)}
header small{color:var(--accent);font-weight:750}
h1{font-size:clamp(20px,3vw,28px);margin:1px 0 0;overflow-wrap:anywhere}
nav{display:flex;gap:8px;align-items:center;flex-wrap:wrap;padding:10px clamp(16px,4vw,52px);
  background:var(--paper);border-bottom:1px solid var(--line)}
button{font:inherit;color:var(--accent);background:var(--group);border:1px solid var(--line);
  border-radius:8px;padding:6px 10px;cursor:pointer;overflow-wrap:anywhere}
button:hover,button:focus-visible{border-color:var(--accent);outline:2px solid transparent}
main{display:grid;grid-template-columns:minmax(0,1fr) minmax(260px,330px);min-height:calc(100vh - 156px)}
#graph{overflow:auto;min-height:340px;padding:22px;display:grid;align-items:start;
  background-image:radial-gradient(var(--dot) 1px,transparent 1px);background-size:20px 20px}
svg{display:block;min-width:100%;margin:auto;font-family:inherit}
aside{background:var(--paper);border-left:1px solid var(--line);padding:22px;overflow-wrap:anywhere}
aside h2{margin:0 0 8px;font-size:20px}.subtle{color:var(--muted)}
.description{white-space:pre-wrap;margin:12px 0}.card,.edge{cursor:pointer}
.card .box{fill:var(--paper);stroke:var(--line);stroke-width:2}
.card.folder .box{fill:var(--group)}
.card:hover .box,.card:focus-visible .box,.card[aria-pressed=true] .box{stroke:var(--accent);stroke-width:3}
.card text{fill:var(--ink);pointer-events:none}.card .meta{fill:var(--muted);font-size:12px}
.edge .visible{fill:none;stroke:var(--edge);stroke-width:2;pointer-events:none}
.edge.import .visible{stroke-dasharray:6 4}
.edge:hover .visible,.edge:focus-visible .visible,.edge[aria-pressed=true] .visible{stroke:var(--accent);stroke-width:3}
.edge .hit{fill:none;stroke:transparent;stroke-width:12}
.badge{fill:var(--paper);stroke:var(--line);pointer-events:none}
.count{fill:var(--accent);font-size:12px;pointer-events:none}
.link-detail{padding:10px 0;border-top:1px solid var(--line);display:grid;gap:7px}
.link-detail button{text-align:left}.empty{margin:auto;color:var(--muted)}
@media(max-width:740px){main{grid-template-columns:minmax(0,1fr)}aside{border-left:0;border-top:1px solid var(--line)}}
</style>
</head>
<body>
<header><small>AIL Studio</small><h1 id="project"></h1></header>
<nav id="path"></nav>
<main><section id="graph"></section><aside id="details" aria-live="polite"></aside></main>
<script id="data" type="application/json">/*PROJECT_DATA*/</script>
<script>
'use strict';
const data=JSON.parse(document.getElementById('data').textContent);
const {labels, levels, nodes}=data;
const graph=document.getElementById('graph'), details=document.getElementById('details');
const breadcrumbs=document.getElementById('path');
let level='', active=null;
document.documentElement.lang=data.language;
document.title=data.project+' · AIL Studio';
document.getElementById('project').textContent=data.project;
breadcrumbs.setAttribute('aria-label',labels.overview);
graph.setAttribute('aria-label',labels.graph);

function html(tag,text,cls) {
  const el=document.createElement(tag);
  if(text!==undefined)el.textContent=text;
  if(cls)el.className=cls;
  return el;
}
function svg(tag,attributes={}) {
  const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,value] of Object.entries(attributes))el.setAttribute(key,value);
  return el;
}
function action(text,fn) {
  const button=html('button',text);
  button.addEventListener('click',fn);
  return button;
}
function interactive(el,text,fn) {
  el.setAttribute('tabindex','0');
  el.setAttribute('role','button');
  el.setAttribute('aria-label',text);
  el.setAttribute('aria-pressed','false');
  el.addEventListener('click',fn);
  el.addEventListener('keydown',event=>{
    if(event.key==='Enter'||event.key===' ') {event.preventDefault();fn();}
  });
}
function select(el) {
  if(active)active.setAttribute('aria-pressed','false');
  active=el;
  if(active)active.setAttribute('aria-pressed','true');
}
function panel(title,text) {
  details.replaceChildren(html('h2',title));
  if(text!==undefined)details.append(html('p',text||labels.noDescription,'description'));
}
function groupName(path) {return path?path.split('/').at(-1):labels.overview;}
function endpoint(key) {return key.startsWith('folder:')?groupName(key.slice(7)):key.slice(5);}
function showNode(name,jump=false) {
  const node=nodes[name];
  if(jump)draw(node.folder);
  select([...graph.querySelectorAll('.card')].find(el=>el.dataset.node===name)||null);
  panel(name,node.description);
  for(const kind of ['incoming','outgoing']){
    if(!node[kind].length)continue;
    const links=html('section',undefined,'link-detail');
    links.append(html('strong',labels[kind]));
    for(const [relation,other] of node[kind]){
      links.append(action(other+' · '+relation,()=>showNode(other,true)));
    }
    details.append(links);
  }
  if(jump&&active){active.focus({preventScroll:true});active.scrollIntoView({block:'nearest',inline:'nearest'});}
}
function showEdge(edge,el) {
  select(el);
  panel(endpoint(edge.source)+' → '+endpoint(edge.target));
  details.append(html('p',(edge.kind==='import'?labels.imports:labels.relations)+' · '+edge.members.length,'subtle'));
  for(const [source,relation,target] of edge.members) {
    const item=html('div',undefined,'link-detail');
    item.append(html('strong',relation),action(labels.source+' › '+source,()=>showNode(source,true)),
                action(labels.target+' › '+target,()=>showNode(target,true)));
    details.append(item);
  }
}
function draw(path) {
  level=path;
  active=null;
  const view=levels[path];
  breadcrumbs.replaceChildren();
  const ancestors=[''];
  const parts=path?path.split('/'):[];
  for(let i=0;i<parts.length;i++)ancestors.push(parts.slice(0,i+1).join('/'));
  for(const ancestor of ancestors) {
    if(ancestor)breadcrumbs.append(html('span','›','subtle'));
    breadcrumbs.append(ancestor===path?html('strong',groupName(ancestor)):
                       action(groupName(ancestor),()=>draw(ancestor)));
  }
  panel(groupName(path),view.description);
  graph.replaceChildren();
  if(!view.cards.length){graph.append(html('p',labels.empty,'empty'));return;}
  let left=Infinity,top=Infinity,right=-Infinity,bottom=-Infinity;
  function bound(x,y){left=Math.min(left,x);right=Math.max(right,x);top=Math.min(top,y);bottom=Math.max(bottom,y);}
  for(const card of view.cards){bound(card.x,card.y);bound(card.x+data.width,card.y+data.height);}
  for(const edge of view.edges)for(const [x,y] of edge.points)bound(x,y);
  const w=right-left+40,h=bottom-top+40;
  const drawing=svg('svg',{width:w,height:h,viewBox:[left-20,top-20,w,h].join(' ')});
  const defs=svg('defs');
  const arrow=svg('marker',{id:'arrow',viewBox:'0 0 9 9',refX:8,refY:4.5,markerWidth:7,markerHeight:7,orient:'auto'});
  arrow.append(svg('path',{d:'M 0 0 L 9 4.5 L 0 9 z',fill:'var(--edge)'}));
  defs.append(arrow);
  drawing.append(defs);
  const badges=[];
  for(const edge of view.edges){
    const group=svg('g',{class:'edge '+edge.kind});
    const points=edge.points.map(point=>point.join(',')).join(' ');
    group.append(svg('polyline',{class:'visible',points,'marker-end':'url(#arrow)'}),
                 svg('polyline',{class:'hit',points}));
    const title=endpoint(edge.source)+' → '+endpoint(edge.target)+' · '+edge.count;
    group.append(svg('title'));
    group.lastChild.textContent=title;
    interactive(group,title,()=>showEdge(edge,group));
    drawing.append(group);
    if(edge.count>1){
      let longest=-1,x,y;
      for(let i=1;i<edge.points.length;i++){
        const [a,b]=edge.points[i-1], [c,d]=edge.points[i];
        const distance=Math.abs(a-c)+Math.abs(b-d);
        if(distance>longest){longest=distance;x=(a+c)/2;y=(b+d)/2;}
      }
      const badge=svg('circle',{class:'badge',cx:x,cy:y,r:10});
      const count=svg('text',{class:'count',x,y:y+4,'text-anchor':'middle'});
      count.textContent=edge.count;
      badges.push(badge,count);
    }
  }
  drawing.append(...badges);
  for(const card of view.cards){
    const isFolder=card.path!==undefined;
    const title=isFolder?groupName(card.path):card.title;
    const group=svg('g',{class:'card'+(isFolder?' folder':''),transform:'translate('+card.x+' '+card.y+')'});
    const {width,height}=data;
    group.append(svg('rect',{class:'box',width,height,rx:12}));
    if(!isFolder)group.dataset.node=title;
    const name=svg('text',{x:16,y:35,'font-size':17,'font-weight':650});
    const characters=[...title];
    name.textContent=characters.length>12?characters.slice(0,12).join('')+'…':title;
    const meta=svg('text',{class:'meta',x:16,y:65});
    meta.textContent=isFolder?labels.nodes+' '+card.count+'  ›':labels.node;
    const tooltip=svg('title');tooltip.textContent=title;
    group.append(name,meta,tooltip);
    interactive(group,title,()=>isFolder?draw(card.path):showNode(title));
    drawing.append(group);
  }
  graph.append(drawing);
  graph.scrollTo(0,0);
}
draw(level);
</script>
</body>
</html>
"""
