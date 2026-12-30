"""Parametric MX caps, in millimetres. +Z is up and -Y faces the user."""
import math

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold

PROFILES = {
    'flat': ('Plano', 'Perfil uniforme de tapa plana.', False, False),
    'dsa': ('DSA', 'Perfil uniforme con concavidad esférica.', True, False),
    'sa': ('SA', 'Perfil alto y esculpido por fila.', True, True),
    'low': ('Bajo ergonómico', 'Perfil bajo esculpido con concavidad cilíndrica.', True, True),
}
HEIGHT = {'flat': 8.5, 'dsa': 7.6, 'sa': 12.0, 'low': 5.9}


def variants():
    for profile in PROFILES:
        if profile in ('flat', 'dsa'):
            yield profile, '1u', 'any'
            yield profile, '1.5u', 'any'
        else:
            for row in ('r1', 'r2', 'r3', 'thumb'):
                yield profile, '1u', row
            yield profile, '1.5u', 'thumb'


def rounded_rect(width, length, radius, quality):
    return CrossSection.square((width - 2 * radius, length - 2 * radius), True).offset(radius, quality=quality)


def build_cap(profile, size, row, clearance=.1, quick=False):
    if (profile, size, row) not in set(variants()):
        raise ValueError('unsupported profile, size or row')
    if not 0 <= clearance <= .5:
        raise ValueError('clearance must be between 0 and 0.5 mm')
    q = 16 if quick else 32
    h = HEIGHT[profile]
    length = 27 if size == '1.5u' else 18
    top_length = 21.7 if size == '1.5u' else 12.7
    # Rounded-rectangle sections taper to the finger surface; inner draft follows
    # the same slope, with more than 1.2 mm radial wall and 1.5 mm roof.
    # Convex hull of rounded-rectangle slices: draft plus a rounded/chamfered
    # upper lip. Extra near-top slices approximate the vertical edge radius.
    slices = [(0, 18, length, 1.1),
              (h-.55, 13.6, top_length+.9, 1.0),
              (h-.35, 13.5, top_length+.8, 1.0),
              (h-.18, 13.25, top_length+.55, .9),
              (h-.05, 13.0, top_length+.3, .9),
              (h, 12.7, top_length, .8)]
    points = []
    for z, width, depth, radius in slices:
        for polygon in rounded_rect(width, depth, radius, q).to_polygons():
            points.extend((x, y, z) for x, y in polygon)
    outside = Manifold.hull_points(np.asarray(points))
    inside = rounded_rect(15.4, length - 2.6, 1.0, q).extrude(h - 2.5, scale_top=(10.7 / 15.4, (top_length - 2) / (length - 2.6))).translate((0, 0, -.02))
    shell = outside - inside
    if profile in ('dsa', 'sa'):
        radius = 24 if profile == 'dsa' else 26
        dish = Manifold.sphere(radius, q * 2).scale((1, 1.5 if size == '1.5u' else 1, 1)).translate((0, 0, h + radius - 1))
        shell = shell - dish
    elif profile == 'low':
        radius = 28
        dish = Manifold.cylinder(60, radius, quality=q * 4, center=True).rotate((90, 0, 0)).translate((0, 0, h + radius - .65))
        shell = shell - dish
    if profile in ('sa', 'low'):
        slope = {'r1': .045, 'r2': 0, 'r3': -.045, 'thumb': .025}[row]
        shell = shell.warp(lambda v: (v[0], v[1], v[2] + slope * v[1] * max(v[2], 0) / h))
    # The plug is tied into the roof. Low caps necessarily have a shallower
    # blind cross than taller caps to preserve material above the switch.
    stem_bottom = .2
    stem = Manifold.cylinder(h - 2.3 - stem_bottom, 2.75, quality=q).translate((0, 0, stem_bottom))
    cap = shell + stem
    width = 1.25 + clearance
    depth = 3.35 if profile == 'low' else 4.0
    # Proven socket (Printables "Simple Cherry MX keycap"): 4.10 x 1.35 mm at 0.10 clearance.
    arm = 4.0 + clearance
    cross = (CrossSection.square((arm, width), True) + CrossSection.square((width, arm), True)).extrude(depth + .04).translate((0, 0, stem_bottom - .02))
    return cap - cross


def trimesh_of(manifold):
    mesh = manifold.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3], faces=np.asarray(mesh.tri_verts), process=False)


def stroke(points, width=.75, quality=16):
    result = CrossSection()
    for a, b in zip(points, points[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy)
        if length:
            bar = CrossSection.square((length, width), True).rotate(math.degrees(math.atan2(dy, dx))).translate(((a[0]+b[0])/2, (a[1]+b[1])/2))
            result += bar + CrossSection.circle(width/2, quality).translate(a) + CrossSection.circle(width/2, quality).translate(b)
    return result


# Single-line segment font, in a 4 x 6 mm cell; no external font dependency.
FONT = {
'A': [[(0,0),(2,6),(4,0)],[(.7,2),(3.3,2)]], 'B': [[(0,0),(0,6),(3,6),(4,5),(3,3),(0,3)],[(3,3),(4,2),(3,0),(0,0)]],
'C': [[(4,5.5),(3,6),(1,6),(0,5),(0,1),(1,0),(3,0),(4,.5)]], 'D': [[(0,0),(0,6),(2.5,6),(4,4.5),(4,1.5),(2.5,0),(0,0)]],
'E': [[(4,6),(0,6),(0,0),(4,0)],[(0,3),(3,3)]], 'F': [[(0,0),(0,6),(4,6)],[(0,3),(3,3)]],
'G': [[(4,5),(3,6),(1,6),(0,5),(0,1),(1,0),(4,0),(4,3),(2,3)]], 'H': [[(0,0),(0,6)],[(4,0),(4,6)],[(0,3),(4,3)]],
'I': [[(0,6),(4,6)],[(2,6),(2,0)],[(0,0),(4,0)]], 'J': [[(0,1),(1,0),(3,0),(4,1),(4,6)]],
'K': [[(0,0),(0,6)],[(4,6),(0,3),(4,0)]], 'L': [[(0,6),(0,0),(4,0)]],
'M': [[(0,0),(0,6),(2,3),(4,6),(4,0)]], 'N': [[(0,0),(0,6),(4,0),(4,6)]],
'O': [[(1,0),(0,1),(0,5),(1,6),(3,6),(4,5),(4,1),(3,0),(1,0)]], 'P': [[(0,0),(0,6),(3,6),(4,5),(4,4),(3,3),(0,3)]],
'Q': [[(1,0),(0,1),(0,5),(1,6),(3,6),(4,5),(4,1),(3,0),(1,0)],[(2,2),(4,-.5)]],
'R': [[(0,0),(0,6),(3,6),(4,5),(4,4),(3,3),(0,3)],[(2,3),(4,0)]],
'S': [[(4,5.5),(3,6),(1,6),(0,5),(0,4),(4,2),(4,1),(3,0),(1,0),(0,.5)]], 'T': [[(0,6),(4,6)],[(2,6),(2,0)]],
'U': [[(0,6),(0,1),(1,0),(3,0),(4,1),(4,6)]], 'V': [[(0,6),(2,0),(4,6)]],
'W': [[(0,6),(.7,0),(2,3),(3.3,0),(4,6)]], 'X': [[(0,6),(4,0)],[(4,6),(0,0)]],
'Y': [[(0,6),(2,3),(4,6)],[(2,3),(2,0)]], 'Z': [[(0,6),(4,6),(0,0),(4,0)]],
',': [[(2,1),(1.5,-.3)]], '.': [[(1.8,.3),(2.2,.3)]], '-': [[(.5,3),(3.5,3)]],
'0': [[(1,0),(0,1),(0,5),(1,6),(3,6),(4,5),(4,1),(3,0),(1,0)]],
'1': [[(1,5),(2,6),(2,0)],[(1,0),(3,0)]], '2': [[(0,5),(1,6),(3,6),(4,5),(4,4),(0,0),(4,0)]],
'5': [[(4,6),(0,6),(0,3),(3,3),(4,2),(4,1),(3,0),(0,0)]]}
FONT['Ñ'] = FONT['N'] + [[(.3,7),(1.2,7.5),(2.6,7),(3.7,7.5)]]


def legend_shape(kind, char=None, quick=False):
    q = 16 if quick else 32
    if kind == 'v':
        # The two filled paths in assets/velion-v-mark.svg, scaled to 10 mm.
        polys = [[(10,18),(33,18),(57,83),(50,92)],[(67,18),(91,18),(64,71),(57.5,62.5),(72,33),(65.5,33)]]
        return CrossSection([np.array([((x-50)*.12, (55-y)*.12) for x,y in reversed(p)]) for p in polys])
    if kind == 'orb':
        outer = CrossSection.circle(1, q*2).scale((5.5, 2.45))
        inner = CrossSection.circle(1, q*2).scale((4.8, 1.75))
        ring = outer - inner
        result = ring.rotate(-13) + ring.rotate(72) + CrossSection.circle(1.3, q)
        result += CrossSection(np.array([(0,1.8),(.25,.25),(1.8,0),(.25,-.25),(0,-1.8),(-.25,-.25),(-1.8,0),(-.25,.25)][::-1]))
        for x,y,r in [(-4.3,-.5,.68),(2.65,4.05,.65),(.48,-4.7,.68)]:
            result += CrossSection.circle(r,q).translate((x,y))
        return result
    if kind == 'letter':
        paths = FONT[char]
        result = CrossSection()
        for path in paths:
            result += stroke([(x-2,y-3) for x,y in path], quality=q)
        return result
    raise ValueError('unknown legend')


def pocket(cap, profile, size, row, shape, quick=False):
    # Intersect projected 2D artwork with the upper 0.6 mm skin. The offset
    # is vertical, keeping the inlay exactly coincident with the dish surface.
    h = HEIGHT[profile]
    skin = cap - cap.translate((0, 0, -.6))
    # Artwork is restricted to the top outline, rather than the tapered sides.
    top_length = 21.7 if size == '1.5u' else 12.7
    shape = shape ^ rounded_rect(12.2, top_length - .5, .8, 16 if quick else 32)
    bottom = h - .6 if profile == 'flat' else h - 2
    upper = Manifold.cube((50, 60, 10)).translate((-25, -30, bottom))
    inlay = cap ^ skin ^ upper ^ shape.extrude(20).translate((0, 0, -1))
    return cap - inlay, inlay
