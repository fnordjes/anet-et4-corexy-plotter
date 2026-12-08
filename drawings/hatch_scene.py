"""Any cube-scene-editor scene as plotter hatching. The lightest of the scene's three colours is the paper;
each other colour (background, lit sides, shadows) becomes a pen, hatched in folded lines.

Usage: python hatch_scene.py geometry.json out-prefix scene.json [side_mm [centre_x centre_y]]
"""
import json,sys,math
from shapely.geometry import Polygon,LineString,box
from shapely.ops import unary_union,linemerge
src,pre,scn=sys.argv[1:4]; SIDE=float(sys.argv[4]) if len(sys.argv)>4 else 190
INS=.6; SP=1.9; SPB=2.3
S=json.load(open(scn,encoding='utf-8')); G=json.load(open(src))
ow,oh=S["output"]["width"]/10,S["output"]["height"]/10; k=SIDE/max(ow,oh); W,H=ow*k,oh*k
CX,CY=(float(a) for a in sys.argv[5:7]) if len(sys.argv)>6 else (105,20+H/2)   # centre on the 210x297 SVG sheet
X0,Y0=CX-W/2,CY-H/2
T=lambda p:[X0+p[0]*k,Y0+p[1]*k]; FR=box(X0,Y0,X0+W,Y0+H)
G['ground']=[[T(p) for p in q] for q in G['ground']]
for f in G['faces']: f['q']=[T(p) for p in f['q']]; f['shadows']=[[T(p) for p in q] for q in f['shadows']]
for o in G['order']: o['p']=[T(p) for p in o['p']]
def poly(p):
    q=Polygon(p); return q if q.is_valid else q.buffer(0)
def polys(g): 
    return [x for x in getattr(g,'geoms',[g]) if x.geom_type=='Polygon' and x.area>8]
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
lum=lambda c:sum(int(c[i:i+2],16)*w for i,w in ((1,.3),(3,.59),(5,.11)))
col={'background':S['style']['background'].lower(),'lit':S['style']['cube'].lower(),'shadow':S['style']['shadow'].lower()}
paper=max(col.values(),key=lum); pens={c:[] for c in set(col.values()) if c!=paper}
front=Polygon(); vis={}
for o in reversed(G['order']):
    p=poly(o['p']); vis.setdefault(o['f'],[]).append(p.difference(front)); front=unary_union([front,p.buffer(.002)])
for i,vs in vis.items():
    f=G['faces'][i]; v=gone(unary_union([x.buffer(.004) for x in vs]).intersection(FR))
    sh=v if f['lum']<=1e-6 else gone(unary_union([poly(s) for s in f['shadows']]+[Polygon()]).intersection(v))
    lit=gone(v.difference(sh))
    if not sh.is_empty and col['shadow']!=paper: pens[col['shadow']]+=facehatch(f,sh,SP,True)
    if not lit.is_empty and col['lit']!=paper: pens[col['lit']]+=facehatch(f,lit,SP*(1.35 if f['lum']>.6 else 1),f['ny']>.5)
gr=gone(unary_union([poly(p) for p in G['ground']]+[Polygon()]).intersection(FR).difference(front))
bg=gone(FR.difference(front).difference(gr))
for reg,c,sp in ((gr,col['shadow'],SP),(bg,col['background'],SPB)):
    if c!=paper:
        for pg in polys(reg.buffer(-INS)): pens[c]+=flathatch(pg,sp)
order=sorted(pens,key=lum,reverse=True)                     # lighter pens first
for n,c in enumerate(order,1):
    ls=[l for l in pens[c] if LineString(l).length>6]; name=f'{pre}-{n}-{c[1:]}.svg'
    open(name,'w').write('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">'+f'<g fill="none" stroke="{c}" stroke-width="1" stroke-linecap="round" stroke-linejoin="round">'+''.join('<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in l)+'"/>' for l in ls)+'</g></svg>')
    print(name.split('/')[-1],len(ls),'strokes',round(sum(LineString(x).length for x in ls)/1000,1),'m')
print('paper',paper)
