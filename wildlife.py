"""Small, native-resolution animal studies for the living landscape plates."""
from math import cos, pi, sin

from PIL import Image, ImageDraw, ImageFilter


def _ease(u):
    u = min(1, max(0, u))
    return u*u*(3-2*u)


def whale(im, age, direction, variation):
    """A surfacing humpback, from first breath to the last widening rings."""
    # Closer to shore than the offshore stacks; stay left of the surf line.
    x = round(59 + 43*variation + direction*(54*age-22))
    y = round(167 + 3*variation)
    d = ImageDraw.Draw(im)

    def pt(a, b):
        return x + direction*round(a), y + round(b)

    # The back rolls forward and out of sight before the flukes lift.
    arch = _ease(age*5) * (1-_ease((age-.30)*4))
    if arch:
        back = [(-22,0),(-15,-2),(-12,-4),(-13,-7),(-10,-6),(-8,-5),
                (-2,-7),(6,-8),(13,-7),(19,-4),(23,0)]
        d.polygon([pt(a*arch,b*arch) for a,b in back], 0)
        if arch > .65:
            d.line([pt(a*arch,b*arch) for a,b in [(-2,-6),(6,-7),(12,-6)]], 235)

    # A short, wind-torn blow. Droplets fan out and fall independently.
    breath = (age-.11)*4
    if 0 < breath < 1:
        for j in range(15):
            u = breath*1.35 - j*.024
            if 0 < u < 1:
                h = 4*u*(1-u)*(11+j%5)
                a = 10 + u*(j-5)*1.4
                if j%3 == 0:
                    d.line([pt(a-1,-6-h),pt(a-1,-4-h)], 0)
                d.line([pt(a,-6-h),pt(a-.4,-4-h)], 255)
        plume = round(10*sin(pi*breath))
        d.line([pt(10,-6),pt(11,-6-plume)], 0)
        d.line([pt(11,-6),pt(12,-6-plume)], 255)

    # Clip the sinking tail at the waterline, rather than shrinking it away.
    lift = _ease((age-.42)*5) * (1-_ease((age-.66)*4.8))
    if lift:
        spread = .42 + .58*_ease((age-.41)*5)
        def tail(a,b):
            return pt(-10+a*spread, min(0, b+17*(1-lift)+a*(age-.64)))
        flukes = [(-3,0),(-3,-5),(-6,-8),(-13,-10),(-16,-13),(-18,-17),
                  (-13,-15),(-6,-15),(-2,-14),(0,-11),(3,-14),(7,-15),
                  (13,-15),(18,-17),(15,-12),(12,-10),(6,-8),(3,-5),(2,0)]
        d.polygon([tail(a,b) for a,b in flukes], 0)
        for s in (-1,1):
            d.line([tail(s*a,b) for a,b in [(3,-11),(6,-13),(10,-13)]], 255)
            if .6 < age < .8:
                for j in range(3):
                    u = ((age-.6)*9 + j/3) % 1
                    d.point(tail(s*(9+j*2), -10+u*u*11),255)

    # Foaming edges and broken reflections.
    w = round(23*min(1, age*6, (1-age)*6))
    if w:
        for j in range(4):
            q = round(3*sin(age*22+j*4) - 10*_ease((age-.35)*4))
            r = round(w*(1-.18*j))
            d.line([pt(q-r,1+j),pt(q+r,1+j)], (255,0,245,120)[j])
        d.line([pt(-w-5,0),pt(-w+3,0)],255)


def deer(im, age, direction, variation):
    """Mule deer stepping between the pines, pausing to browse."""
    # Stop mid-stride, then pick up the same footfall after grazing.
    walk = .5*(_ease(age/.35) + _ease((age-.64)/.36))
    x = round(239 + 10*variation + direction*100*(walk-.5))
    ground = round(187 - .12*(x-203))
    stride = walk*5*2*pi
    bob = round(.7*cos(2*stride))
    graze = _ease((age-.33)*10)*(1-_ease((age-.51)*11))
    # Fade the pale edge into the two dark stands of firs, leaving only a
    # silhouette there. Draw locally so the surrounding plate stays intact.
    left, top = x-35, ground-40
    silhouette = Image.new('L',(71,43))
    d = ImageDraw.Draw(silhouette)

    def pt(a,b):
        return 35+round(direction*a), 40+round(b)

    def shape(*pts):
        outline = [pt(a,b+bob) for a,b in pts]
        d.polygon(outline,255)

    # The hooves on the planted half of the stride travel back relative to
    # the shoulder. Fold the hocks on the return, offsetting all four feet.
    for hip,shift in [(-9,0),(9,.63)]:
        for side in (-1,1):
            a = stride + shift + side*pi/2
            reach = 5*sin(a)
            lift = 3*max(0,cos(a))
            leg = [pt(hip,-15+bob),pt(hip+reach*.44-2,-8-lift),
                   pt(hip+reach,-1-lift),pt(hip+reach+1,-lift)]
            d.line(leg,255)
            d.line(leg[:2],255,2)
    shape((-13,-18),(-11,-22),(-7,-23),(3,-22),(10,-23),(13,-19),
          (11,-12),(8,-12),(4,-14),(-5,-15),(-10,-11),(-13,-15))

    # Swing the long neck down, tipping the ears separately from the muzzle.
    angle = -1.05 + 2.06*graze
    hx = 10 + 13*cos(angle)
    hy = -19 + 13*sin(angle) + graze*(1+sin(58*age))
    nx, ny = -sin(angle), cos(angle)
    shape((10-4*nx,-19-4*ny),(hx-2*nx,hy-2*ny),
          (hx+2*nx,hy+2*ny),(10+4*nx,-19+4*ny))
    ear = round(1.6*sin(42*age))
    shape((hx-2,hy+1),(hx-5,hy-5),(hx,hy-2),(hx+2+ear,hy-6),
          (hx+2,hy-2),(hx+4,hy-1),(hx+8-4*graze,hy+2+3*graze),
          (hx+7-4*graze,hy+4+3*graze),(hx,hy+3))
    # One fine rim around the whole silhouette, not around individual limbs.
    matte = silhouette.filter(ImageFilter.MaxFilter(3))
    d.line([pt(-12,-19+bob),pt(-10,-16+bob),pt(-10,-14+bob)],0)
    d.point(pt(hx+2,hy+bob),0)
    opacity = min(1,age*9,(1-age)*9)
    if opacity < 1:
        matte = matte.point(lambda v: v*opacity)
    im.paste(silhouette.point(lambda v: 255-v),(left,top),matte)
