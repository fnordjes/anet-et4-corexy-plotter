"""Aerial: orange outlines, shadows as folded dark lines, cropped to the editor's 3:4 frame."""
import json,sys,math
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union,linemerge
src,pre=sys.argv[1],sys.argv[2]
INS=.8; SP=2.2; X0,Y0,W,H=10,14,190,190*4/3   # frame on the sheet, mm
G=json.load(open(src)); k=W/90; T=lambda p:[X0+p[0]*k,Y0+p[1]*k]; FR=box(X0,Y0,X0+W,Y0+H)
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
def gone(g): return unary_union([x for x in getattr(g,'geoms',[g]) if x.geom_type=='Polygon']+[Polygon()])
front=Polygon(); vis={}
for o in reversed(G['order']):
    p=poly(o['p']); vis.setdefault(o['f'],[]).append(p.difference(front)); front=unary_union([front,p.buffer(.002)])
dark=[]; cand=[]
for i,vs in vis.items():
    f=G['faces'][i]; v=gone(unary_union([x.buffer(.004) for x in vs]).intersection(FR))
    sh=v if f['lum']<=1e-6 else unary_union([poly(s) for s in f['shadows']]+[Polygon()]).intersection(v)
    if not sh.is_empty: dark+=facehatch(f,gone(sh),SP,True)
    for pg in getattr(v,'geoms',[v]):
        if pg.is_empty or pg.buffer(-.7).is_empty: continue      # slivers
        for r in [pg.exterior,*pg.interiors]: cand.append(r.simplify(.06).intersection(FR.buffer(-.15)))
gr=unary_union([poly(p) for p in G['ground']]+[Polygon()]).intersection(FR).difference(front)
for pg in polys(gr.buffer(-INS)): dark+=flathatch(pg,SP)
dark=[l for l in dark if len(l)>3 or LineString(l).length>6]
orange=[]; done=Polygon()
for c in sorted(cand,key=lambda g:-g.length):                   # every shared edge once
    r=c.difference(done); r=linemerge(r) if r.geom_type=='MultiLineString' else r
    ls=[x for x in getattr(r,'geoms',[r]) if x.geom_type=='LineString' and x.length>2]
    orange+=[list(x.coords) for x in ls]; done=unary_union([done]+[x.buffer(.45) for x in ls])
def svg(col,ls):
    return '<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'+f'<g fill="none" stroke="{col}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round">'+''.join('<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in l)+'"/>' for l in ls)+'</g></svg>'
open(pre+'-1-orange.svg','w').write(svg('#ff6b35',orange)); open(pre+'-2-dark.svg','w').write(svg('#2a1e3b',dark))
for n,l in (('orange',orange),('dark',dark)): print(n,len(l),'strokes',round(sum(LineString(x).length for x in l)/1000,1),'m')
