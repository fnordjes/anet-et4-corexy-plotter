"""Alignment sheet: largest drawing area, A4 and A5 corner marks, and a CD guide."""
import math,sys,vpype as vp; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import plot
F=0.009146   # skew correction (M852 I), Marlin applies x - y*F to the motors
# Largest safe drawing area: the travel rescale.py checks, 3 mm inside the homing positions and limits
# (the pen hit the X limit at the left edge closer than that, Quarry A3, 2026-12-11)
X0,X1,Y0,Y1=0,214,-28,300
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
# CD (120 mm, 15 mm hole) centred on the A4 sheet, the centre rescale.py scales around. The outer circle
# lies on the disc's edge and the hole circle shows through the hole; the cross shows through the hole too
# and its ends outside the disc give the axes.
CX,CY,R,RH=105,148.5,60,7.5
def circle(r,n=180): return [(CX+r*math.cos(2*math.pi*i/n),CY+r*math.sin(2*math.pi*i/n)) for i in range(n+1)]
L+=[circle(R),circle(RH,48)]
for dx,dy in ((1,0),(0,1)): L.append([(CX-dx*(R+10),CY-dy*(R+10)),(CX+dx*(R+10),CY+dy*(R+10))])
text('A4',206,3,6,'right'); text('A5',144,3,6,'right'); text('0,0',3,-8,4)
text('CD 120',CX+3,CY-R-9,4); text('max. drawing area %d x %d mm   -   front'%(X1-X0,Y1-Y0),(X0+X1)/2,-23,5,'center')
g=['G21','G90','M400','M280 P0 S65','G4 P%d'%plot.DWELL_MS,'G28 X Y']; bad=0; todo=L[:]; cur=(0,297)
while todo:
    i=min(range(len(todo)),key=lambda i:min(math.dist(cur,todo[i][0]),math.dist(cur,todo[i][-1]))); l=todo.pop(i)
    if math.dist(cur,l[-1])<math.dist(cur,l[0]): l=l[::-1]
    for x,y in l: bad+= not(X0<=x<=X1 and Y0<=y<=Y1 and -3<=x-y*F<=217)
    g+=['G0 X%.2f Y%.2f F3000'%l[0],'M400','M280 P0 S95','G4 P%d'%plot.DWELL_DOWN_MS]+['G1 X%.2f Y%.2f F2000'%p for p in l[1:]]+['M400','M280 P0 S65','G4 P%d'%plot.DWELL_MS]; cur=l[-1]
g+=['G0 X0 Y297 F3000']; open('template/template.gcode','w').write('\n'.join(g)+'\n'); print('out of range:',bad,'strokes',len(L))
s=''.join('<polyline points="'+' '.join(f'{x:.2f},{-y:.2f}' for x,y in l)+'"/>' for l in L)
open('template/template.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -310 234 350" width="702" height="1050" style="background:#fff"><g fill="none" stroke="#111" stroke-width=".5">{s}</g></svg>')
assert bad==0
