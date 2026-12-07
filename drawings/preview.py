"""Draw a preview SVG from finished G-code, so misplaced colours show up.

Usage: python preview.py out.svg a.gcode=#colour=width ...
"""
import re,sys
o='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 210 297" width="630" height="891"><rect width="210" height="297" fill="#fff"/>'
for a in sys.argv[2:]:
    f,col,w=a.split('='); down=False; x=y=0; d=''
    for l in open(f):
        if 'M280' in l: down='S95' in l
        m=re.match(r'G[01] X(\S+) Y(\S+)',l)
        if m:
            nx,ny=float(m[1]),round(297-float(m[2]),3)
            if down: d+=f'M{x:g} {y:g}L{nx:g} {ny:g}'
            x,y=nx,ny
    o+=f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
open(sys.argv[1],'w').write(o+'</svg>')
