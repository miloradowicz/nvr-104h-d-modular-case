"""NVR enclosure icons. 24-unit grid, y down, solid shapes only. Usage: make_icons.py [size_mm]"""
import sys, math, ezdxf
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union as U
from shapely.geometry.polygon import orient
MM=float(sys.argv[1]) if len(sys.argv)>1 else 10.0
W=2.0
def line(*p,w=W,cap='round'): return LineString(p).buffer(w/2,quad_segs=16,cap_style=cap,join_style='round')
def circ(x,y,r): return Point(x,y).buffer(r,quad_segs=32)
def rrect(x0,y0,x1,y1,r): return box(x0+r,y0+r,x1-r,y1-r).buffer(r,quad_segs=16)
def rnd(p,r): return p.buffer(-r,join_style='mitre').buffer(r,quad_segs=16)
def frame(p,w=W): return p.difference(p.buffer(-w,join_style='mitre'))
def arc(cx,cy,r,a,b,n=96): return [(cx+r*math.cos(math.radians(a+(b-a)*i/n)),cy+r*math.sin(math.radians(a+(b-a)*i/n))) for i in range(n+1)]

def lan():
    # RJ45 jack face as an outline (same stroke and rounding as hdmi/vga), 4 contact pins hanging from the top
    o=Polygon([(1,4),(23,4),(23,15.5),(18.5,15.5),(18.5,18.5),(15,18.5),(15,21),(9,21),(9,18.5),(5.5,18.5),(5.5,15.5),(1,15.5)])
    pins=U([rrect(x-.9,5,x+.9,10.5,.3) for x in (6.5,10.2,13.8,17.5)])
    return U([frame(rnd(o,.6)),pins])
def hdmi():
    o=rnd(Polygon([(1,6.5),(23,6.5),(23,13.5),(19,17.5),(5,17.5),(1,13.5)]),.8)
    return U([frame(o),rrect(5.5,10,18.5,12.2,.6)])
def vga():
    # simplified: 4 + 3 pins instead of 5 + 4 + 5, so pins and gaps stay >= 0.6 mm at 10 mm
    o=rnd(Polygon([(.5,4.5),(23.5,4.5),(20.8,19.5),(3.2,19.5)]),2)
    pins=[circ(x,9.9,1.15) for x in (6,10,14,18)]+[circ(x,14.3,1.15) for x in (8,12,16)]
    return U([frame(o),*pins])
def usb():
    # slightly heavier strokes, blunt arrow tip, more room between the heads
    return U([line((12,5.5),(12,19.5),w=2.2),rnd(Polygon([(12,.6),(15.6,6.4),(8.4,6.4)]),.5),circ(12,20.6,2.7),
      line((12,17),(5.6,13.2),(5.6,10.5),w=2.2),circ(5.6,9.4,2.2),
      line((12,14.6),(19,11.2),(19,8),w=2.2),rrect(16.9,4.6,21.1,8.8,.4)])
def plug():
    body=U([box(5,8,19,12),circ(12,12,7).intersection(box(0,12,24,24))])
    return U([rnd(body,.8),line((8.5,2.5),(8.5,9),w=2.4),line((15.5,2.5),(15.5,9),w=2.4),line((12,18),(12,22.5),w=2.4)])
def power():
    return U([line(*arc(12,13,8.5,-55,235),w=2.4),line((12,2.5),(12,12),w=2.4)])
def network():
    return U([rrect(8.5,2,15.5,8.5,1),rrect(1.5,15.5,8.5,22,1),rrect(15.5,15.5,22.5,22,1),
      line((12,8),(12,12)),line((5,16),(5,12),(19,12),(19,16))])
def hdd():
    # simplified: plain platter disc with a hub hole, thicker arm, wider gap around the arm
    case=frame(rrect(3.5,1,20.5,23,2.2))
    platter=circ(12,9.4,4.9).difference(circ(12,9.4,1.5))
    arm=U([line((9.1,17.3),(10.6,13.0),w=2.0),circ(9.1,17.3,1.8)])
    return U([case,platter.difference(arm.buffer(1.6)),arm])
I={'port-lan':lan,'port-hdmi':hdmi,'port-vga':vga,'port-usb':usb,'port-power':plug,'led-power':power,'led-network':network,'led-harddrive':hdd}
def rings(g):
    for p in getattr(g,'geoms',[g]):
        p=orient(p); yield p.exterior; yield from p.interiors
def path(g): return ''.join('M'+'L'.join(f'{x:.3f} {y:.3f}' for x,y in list(r.coords)[:-1])+'Z' for r in rings(g))
S=MM/24; sheet=[]
def dxf(name,items):
    d=ezdxf.new('R2010',units=4)
    for g,ox,oy in items:
        for r in rings(g): d.modelspace().add_lwpolyline([((x+ox)*S,(24-y-oy)*S) for x,y in list(r.coords)[:-1]],close=True)
    d.saveas(name)
for i,(n,f) in enumerate(I.items()):
    g=f().simplify(.002); assert g.is_valid
    b=g.bounds; assert min(b)>=0 and max(b)<=24,(n,b)
    # thinnest solid / gap: opening & closing test; judged on the largest single removed piece,
    # so the many tiny slivers shaved off ordinary corners don't add up to a false "too thin"
    def thin(q):
        for w in [x/20 for x in range(10,80)]:
            rem=q.difference(q.buffer(-w/2).buffer(w/2+.02))
            if max((p.area for p in getattr(rem,'geoms',[rem]) if not p.is_empty),default=0)>.35: return w
        return 9
    print(f'{n:14} solid~{thin(g)*S:.2f}mm gap~{thin(box(-9,-9,33,33).difference(g))*S:.2f}mm at {MM:g}mm')
    open(f'svg/{n}.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{MM:g}mm" height="{MM:g}mm" viewBox="0 0 24 24"><path fill="#000" fill-rule="evenodd" d="{path(g)}"/></svg>\n')
    dxf(f'dxf/{n}.dxf',[(g,0,0)]); sheet.append((g,(i%5)*32 ,(i//5)*32))
open('all-icons.svg','w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{152*S:.3f}mm" height="{56*S:.3f}mm" viewBox="0 0 152 56">'+''.join(f'<path transform="translate({x} {y})" fill-rule="evenodd" d="{path(g)}"/>' for g,x,y in sheet)+'</svg>\n')
dxf('all-icons.dxf',sheet)
