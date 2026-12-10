"""One G-code file per colour, without re-fitting, so both colours share the same origin."""
import sys,tempfile,re,math; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'pipeline'))
import plot,vpype_cli
for a in sys.argv[1:]:
    src=Path(a); out=src.with_suffix('.gcode')
    with tempfile.TemporaryDirectory() as t:
        c=Path(t)/'v.toml'; c.write_text(plot._PROFILE.replace('invert_y = true','vertical_flip = true').format(up=65,down=95,dwell=plot.DWELL_MS,speed=2400,park_y=297.0))
        vpype_cli.execute(f'-c "{c.as_posix()}" read "{src.as_posix()}" linemerge -t 0.1mm filter --min-length 1mm linesort linesimplify -t 0.02mm gwrite -p et4plotter "{out.as_posix()}"')
    out.write_text(plot.prime_pen(out.read_text(),65,95))
    g=out.read_text(); x=y=0; d=0; xs=[];ys=[]
    for m in re.finditer(r'^G[01] X(\S+) Y(\S+)',g,re.M):
        nx,ny=map(float,m.groups()); d+=math.hypot(nx-x,ny-y); x,y=nx,ny; xs.append(x);ys.append(y)
    svgy=[float(v) for p in re.findall(r'points="([^"]+)"',src.read_text()) for v in re.findall(r',([-0-9.]+)',p)]
    assert abs(min(ys)-(297-max(svgy)))<1.5 and abs(max(ys[:-1])-(297-min(svgy)))<1.5, 'Y flip is wrong'
    n=g.count('M280 P0 S95'); print(out.name,'problems:',plot.check_gcode(g,pen_down=95),'| strokes',n,'| X %.1f..%.1f Y %.1f..%.1f'%(min(xs),max(xs),min(ys),max(ys)),'| approx %.0f min'%(d/40/60+n*.4/60))
