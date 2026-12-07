"""Alignment sheet: largest drawing area, A4 and A5 corner marks."""
import math,sys,vpype as vp; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import plot
F=0.009146
# Largest rectangle Marlin corrects for skew everywhere (it silently skips points that would leave the limits)
X0,X1,Y0,Y1=0,216,-29,302
L=[[(X0,Y0),(X1,Y0),(X1,Y1),(X0,Y1),(X0,Y0)]]
def seg(a,b):
    c=[(min(max(x,X0),X1),min(max(y,Y0),Y1)) for x,y in (a,b)]
    if math.dist(*c)>1 and not c[0][0]==c[1][0]==X0: L.append(c)   # the left edge is already drawn
def marks(w,h,n,o=5):
    for x,sx in ((0,-1),(w,1)):
        for y,sy in ((0,-1),(h,1)):
            seg((x-sx*n,y),(x+sx*o,y)); seg((x,y-sy*n),(x,y+sy*o))
marks(210,297,20); marks(148,210,12)
def text(s,x,y,h,al='left'):
    k=25.4/96
    for l in vp.text_line(s,'futural',size=h/k,align=al): L.append([(x+p.real*k,y-p.imag*k) for p in l])
text('A4',206,289,6,'right'); text('A5',144,202,6,'right'); text('0,0',3,-8,4); text('max. drawing area 216 x 331 mm   -   front',108,-23,5,'center')
g=['G21','G90','M400','M280 P0 S65','G4 P300','G28 X Y']; bad=0; todo=L[:]; cur=(0,297)
while todo:
    i=min(range(len(todo)),key=lambda i:min(math.dist(cur,todo[i][0]),math.dist(cur,todo[i][-1]))); l=todo.pop(i)
    if math.dist(cur,l[-1])<math.dist(cur,l[0]): l=l[::-1]
    for x,y in l: bad+= not(-2<=x<=217 and -30<=y<=303 and -3<=x-y*F<=217)
    g+=['G0 X%.2f Y%.2f F3000'%l[0],'M400','M280 P0 S95','G4 P350']+['G1 X%.2f Y%.2f F2000'%p for p in l[1:]]+['M400','M280 P0 S65','G4 P250']; cur=l[-1]
g+=['G0 X0 Y297 F3000']; open('template/template.gcode','w').write(plot.prime_pen('\n'.join(g)+'\n',65,95)); print('out of range:',bad,'strokes',len(L))
s=''.join('<polyline points="'+' '.join(f'{x:.2f},{-y:.2f}' for x,y in l)+'"/>' for l in L)
open('template/template.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -310 236 350" width="708" height="1050" style="background:#fff"><g fill="none" stroke="#111" stroke-width=".5">{s}</g></svg>')
assert bad==0
