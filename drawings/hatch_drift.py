import json,sys,math
from shapely.geometry import Polygon,LineString,MultiLineString
from shapely.ops import unary_union,linemerge
from shapely import set_precision
src,pre=sys.argv[1],sys.argv[2]
INS=.75
G=json.load(open(src)); OX=OY=0.0
pts=[p for q in G['ground'] for p in q]+[p for f in G['faces'] for p in f['q']]
x0,x1=min(p[0] for p in pts),max(p[0] for p in pts); y0,y1=min(p[1] for p in pts),max(p[1] for p in pts)
k=min(180/(x1-x0),261/(y1-y0)); T=lambda p:[105+(p[0]-(x0+x1)/2)*k,148.5+(p[1]-(y0+y1)/2)*k]
G['ground']=[[T(p) for p in q] for q in G['ground']]
for f in G['faces']: f['q']=[T(p) for p in f['q']]; f['shadows']=[[T(p) for p in q] for q in f['shadows']]
for o in G['order']: o['p']=[T(p) for p in o['p']]
def poly(p):
    q=Polygon(p); return q if q.is_valid else q.buffer(0)
def polys(g): 
    return [x for x in getattr(g,'geoms',[g]) if x.geom_type=='Polygon' and x.area>5]
def lines(g):
    return [x for x in getattr(g,'geoms',[g]) if x.geom_type=='LineString' and x.length>1.2]
def chain(segs_by_line,reg,maxgap):
    """Serpentine: join neighbouring hatch lines along the region edge to save pen lifts."""
    cover=reg.buffer(.08); out=[]; cur=None; last=-9
    pool=[[i,list(s.coords)] for i,ss in enumerate(segs_by_line) for s in ss]
    while pool:
        pick=None
        if cur:
            e=cur[-1]
            for k,(i,c) in enumerate(pool):
                if i!=last+1: continue
                for r in (0,1):
                    s=c[-1] if r else c[0]; d=math.dist(e,s)
                    if d<maxgap and (pick is None or d<pick[0]) and cover.covers(LineString([e,s])): pick=(d,k,r)
        if pick:
            i,c=pool.pop(pick[1]); cur+= c[::-1] if pick[2] else c; last=i
        else:
            if cur: out.append(cur)
            i,c=pool.pop(0); cur=list(c); last=i
    if cur: out.append(cur)
    return out
def facehatch(f,reg,sp,along):
    """Lines follow the cube face in perspective; constant tone on paper."""
    a,b,c,d=f['q']
    up=lambda i,j:abs(f['v'][i][1]-f['v'][j][1])
    vert=up(0,3)>up(0,1)                    # hatch lines run a->d
    if (along!=vert) if abs(f['ny'])<.5 else along: a,b,c,d=b,c,d,a
    w=poly(f['q']).area/max(.1,(math.dist(a,d)+math.dist(b,c))/2); n=max(2,round(w/sp))
    res=[]
    for pg in polys(reg):
        in_=pg.buffer(-INS); sl=[]
        for k in range(n):
            t=(k+.5)/n
            l=LineString([(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t),(d[0]+(c[0]-d[0])*t,d[1]+(c[1]-d[1])*t)])
            sl.append(lines(l.intersection(in_)))
        res+=chain(sl,in_,sp*2.8)
    return res
def flathatch(reg,sp):
    res=[]
    for pg in polys(reg):
        x0,y0,x1,y1=pg.bounds; sl=[]; k=math.ceil(y0/sp)
        while k*sp<y1: sl.append(lines(LineString([(x0-1,k*sp),(x1+1,k*sp)]).intersection(pg))); k+=1
        res+=chain(sl,pg,sp*2.8)
    return res
# visible parts, front to back
front=Polygon(); vis={}
for o in reversed(G['order']):
    p=poly(o['p'])
    v=p.difference(front)
    vis.setdefault(o['f'],[]).append(v); front=unary_union([front,p.buffer(.002)])
A=[];B=[];edges=[]
for i,vs in vis.items():
    f=G['faces'][i]; v=unary_union([x.buffer(.004) for x in vs])
    sh=v
    if f['lum']>1e-6:
        sh=unary_union([poly(s) for s in f['shadows']]).intersection(v) if f['shadows'] else Polygon()
        A+=facehatch(f,v.difference(sh),2.9 if f['lum']>.62 else 2.1,f['ny']>.5)
    if not sh.is_empty: B+=facehatch(f,sh,2.3 if f['lum']<=1e-6 else 2.3,True)
if G['ground']: B+=flathatch(unary_union([poly(p) for p in G['ground']]).difference(front.buffer(INS)),2.4)
A=[l for l in A if len(l)>3]; B=[l for l in B if len(l)>3]   # folded lines only
def svg(layers):
    s='<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'
    for col,ls in layers:
        s+=f'<g fill="none" stroke="{col}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">'
        s+=''.join('<polyline points="'+' '.join(f'{x+OX:.2f},{y+OY:.2f}' for x,y in l)+'"/>' for l in ls)+'</g>'
    return s+'</svg>'
R,U='#e0482a','#1d2f86'
open(pre+'-1-light.svg','w').write(svg([(R,A)])); open(pre+'-2-dark.svg','w').write(svg([(U,B)])); open(pre+'-preview.svg','w').write(svg([(R,A),(U,B)]))
for n,l in(('A',A),('B',B)): 
    xs=[p[0]+OX for q in l for p in q]; ys=[p[1]+OY for q in l for p in q]
    print(n,len(l),'strokes',round(sum(LineString(x).length for x in l)/1000,1),'m','x %.1f..%.1f y %.1f..%.1f'%(min(xs),max(xs),min(ys),max(ys)))
