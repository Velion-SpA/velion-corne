"""Source inventory for locally supplied keycap STL meshes.

The downloads are untrusted data: only the explicitly enumerated STL files
are opened and they are parsed as meshes, never imported or executed.
"""
from datetime import datetime, timezone
from functools import lru_cache
import importlib.util
import json
from pathlib import Path
import struct
import zlib

import numpy as np
from scipy import ndimage
import trimesh
from manifold3d import Manifold, Mesh

spec = importlib.util.spec_from_file_location('keycaps', Path(__file__).resolve().parent / 'keycaps.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)

UPSTREAM = Path(__file__).resolve().parent.parent / 'upstream'

SOURCES = {
    'klp': {
        'model': '552557-klp-lame-kailh-low-profile-choc-keycaps',
        'author': 'braindefender',
        'license': 'CC BY-SA 4.0',
        'url': 'https://www.printables.com/model/552557-klp-lame-kailh-low-profile-choc-keycaps',
    },
    'mugika': {
        'model': '400911-kailh-choc-ergonomic-sculpted-keycaps',
        'author': 'mugika9',
        'license': 'CC BY-NC 4.0',
        'url': 'https://www.printables.com/model/400911-kailh-choc-ergonomic-sculpted-keycaps',
    },
    'simplemx': {
        'model': '118708-simple-cherry-mx-keycap',
        'author': '3dNerdcave',
        'license': 'CC BY 4.0',
        'url': 'https://www.printables.com/model/118708-simple-cherry-mx-keycap',
    },
}

FILES = {
    'klp': {
        'normal': 'KLP_Lame_Normal.stl',
        'normal_homing': 'KLP_Lame_Normal_Homing.stl',
        'tilted': 'KLP_Lame_Tilted.stl',
        'tilted_0.5up': 'KLP_Lame_Tilted_0.5up.stl',
        'thumb': 'KLP_Lame_Thumb.stl',
        'saddle': 'KLP_Lame_Saddle.stl',
        'saddle_homing': 'KLP_Lame_Saddle_Homing.stl',
        'saddle_tilted': 'KLP_Lame_Saddle_Tilted.stl',
    },
    'mugika': {
        'flat_fixed': 'choc_keycap_flat_fixed.stl',
        'home_fixed': 'choc_keycap_home_fixed.stl',
        'angled': 'choc_keycap_angled.stl',
        'thumb': 'choc_keycap_thumb.stl',
    },
    'simplemx': {'normal': 'Simple-CherryMX-Keycap.stl'},
}


def source_mesh(profile, variant):
    """Load one catalogued STL, refusing traversal and out-of-tree symlinks."""
    try:
        filename = FILES[profile][variant]
        directory = SOURCES[profile]['model'].split('-', 1)[1]
    except KeyError as exc:
        raise ValueError('unknown upstream profile or variant') from exc
    root = UPSTREAM.resolve()
    path = (root / directory / filename).resolve()
    if not path.is_relative_to(root):
        raise ValueError('upstream STL must be inside keycaps/upstream')
    return trimesh.load_mesh(path, file_type='stl')


def oriented_mesh(profile, variant):
    """Return a copy with the finger-facing direction along +Z.

    Mugika's STL has the finger-facing direction along +Y. Rotate the
    original print Z toward -Y; the other models are already upright.
    XY is centered on the source bounding box; no source file is modified.
    """
    mesh = source_mesh(profile, variant).copy()
    if profile == 'mugika':
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    center = (mesh.bounds[0, :2] + mesh.bounds[1, :2]) / 2
    mesh.apply_translation([-center[0], -center[1], 0])
    return mesh


def top_heightmap(mesh, spacing=.1):
    """Rasterize the highest vertical ray hit at each grid point.

    Uses triangle barycentrics, so it does not depend on mesh watertightness
    or optional ray acceleration. Vertical triangles have no projected area.
    Missing samples remain NaN, never fabricated as part of the cap.
    """
    if not np.isfinite(spacing) or spacing <= 0:
        raise ValueError('spacing must be positive and finite')
    bounds = mesh.bounds
    xs = np.arange(bounds[0, 0] + spacing / 2, bounds[1, 0], spacing)
    ys = np.arange(bounds[0, 1] + spacing / 2, bounds[1, 1], spacing)
    heights = np.full((len(ys), len(xs)), -np.inf)
    for triangle in mesh.triangles:
        a, b, c = triangle
        denominator = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1])
        if abs(denominator) < 1e-12:
            continue
        x0 = max(0, np.searchsorted(xs, triangle[:, 0].min(), side='left'))
        x1 = min(len(xs), np.searchsorted(xs, triangle[:, 0].max(), side='right'))
        y0 = max(0, np.searchsorted(ys, triangle[:, 1].min(), side='left'))
        y1 = min(len(ys), np.searchsorted(ys, triangle[:, 1].max(), side='right'))
        if x0 >= x1 or y0 >= y1:
            continue
        x, y = xs[None, x0:x1], ys[y0:y1, None]
        wa = ((b[1]-c[1])*(x-c[0]) + (c[0]-b[0])*(y-c[1])) / denominator
        wb = ((c[1]-a[1])*(x-c[0]) + (a[0]-c[0])*(y-c[1])) / denominator
        wc = 1-wa-wb
        inside = (wa >= -1e-9) & (wb >= -1e-9) & (wc >= -1e-9)
        z = wa*a[2] + wb*b[2] + wc*c[2]
        target = heights[y0:y1, x0:x1]
        np.maximum(target, np.where(inside, z, -np.inf), out=target)
    heights[~np.isfinite(heights)] = np.nan
    return xs, ys, heights


@lru_cache(maxsize=None)
def sampled(profile, variant, spacing):
    return top_heightmap(oriented_mesh(profile, variant), spacing)


def footprint(profile, variant):
    mesh = oriented_mesh(profile, variant)
    return mesh.extents[:2]


def height_solid(xs, ys, height, width, length, inset=.2):
    """Loft a sampled upper surface continuously to its drafted bottom rim."""
    spacing = min(xs[1]-xs[0], ys[1]-ys[0])
    mask = np.isfinite(height)
    mask = ndimage.binary_erosion(mask, iterations=max(1, int(np.ceil(inset / spacing))))
    components, n = ndimage.label(mask)
    if not n:
        raise ValueError('source top has no usable connected interior')
    sizes = np.bincount(components.ravel())
    sizes[0] = 0
    mask = components == sizes.argmax()
    good = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
    iy, ix = np.where(good)
    if not len(ix):
        raise ValueError('source top has no usable grid cells')
    nx = len(xs)
    a = iy*nx + ix
    b = a+1
    c = a+nx
    d = c+1
    faces = np.vstack((np.column_stack((a, b, d)), np.column_stack((a, d, c))))
    used, faces = np.unique(faces, return_inverse=True)
    faces = faces.reshape(-1, 3)
    yy, xx = np.divmod(used, nx)
    z = height[yy, xx]
    z = z + 7.0 - z.min()
    top = np.column_stack((xs[xx], ys[yy], z))
    count = len(top)
    edges = np.vstack((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    canonical = np.sort(edges, axis=1)
    _, index, counts = np.unique(canonical, axis=0, return_index=True, return_counts=True)
    boundary = edges[index[counts == 1]]
    # Smooth the stair-stepped grid outline without moving interior samples.
    successor = {int(a): int(b) for a, b in boundary}
    predecessor = {int(b): int(a) for a, b in boundary}
    if len(successor) != len(boundary) or set(successor) != set(predecessor):
        raise ValueError('sampled top outline is not a simple boundary')
    edge_vertices = np.fromiter(successor, dtype=int)
    previous = np.array([predecessor[i] for i in edge_vertices])
    following = np.array([successor[i] for i in edge_vertices])
    for _ in range(2):
        smoothed = .25*top[previous] + .5*top[edge_vertices] + .25*top[following]
        top[edge_vertices] = smoothed
    bottom = top.copy()
    middle = top.copy()
    normalized = []
    for axis, target in enumerate((width, length)):
        low, high = top[:, axis].min(), top[:, axis].max()
        coordinate = (top[:, axis] - (low+high)/2) / (high-low)
        normalized.append(coordinate * 2)
        bottom[:, axis] = coordinate * target
    # A rounded-square intermediate perimeter surrounds the housing even
    # when the original top's corner radius is unusually large.  Radial
    # projection keeps the sampled boundary's vertex order for the loft.
    radial = (np.abs(normalized[0])**10 + np.abs(normalized[1])**10)**.1
    radial = np.maximum(radial, 1e-12)
    middle[:, 0] = normalized[0] / radial * (width - .1) / 2
    middle[:, 1] = normalized[1] / radial * (length - .1) / 2
    middle[:, 2] = 4.25
    bottom[:, 2] = 0
    a, b = boundary[:, 0], boundary[:, 1]
    side1 = np.column_stack((b, a, a+count))
    side2 = np.column_stack((b, a+count, b+count))
    side3 = np.column_stack((b+count, a+count, a+2*count))
    side4 = np.column_stack((b+count, a+2*count, b+2*count))
    all_faces = np.vstack((faces, faces[:, ::-1]+2*count, side1, side2, side3, side4))
    solid = Manifold(Mesh(np.asarray(np.vstack((top, middle, bottom)), dtype=np.float32),
                          np.asarray(all_faces, dtype=np.uint32)))
    if solid.is_empty():
        raise ValueError(f'sampled top is not manifold: {solid.status()}')
    return solid


def convert(profile, variant, footprint_mode, clearance=.1, quick=False, size='1u'):
    if profile not in ('klp', 'mugika', 'simplemx') or footprint_mode not in ('original', 'scaled') or size not in ('1u', '1.5u'):
        raise ValueError('unknown conversion profile, size or footprint')
    if not 0 <= clearance <= .5:
        raise ValueError('clearance must be between 0 and 0.5 mm')
    xs, ys, height = sampled(profile, variant, .4 if quick else .2)
    if profile == 'simplemx':
        # Ignore the original tapered sides; sample only its essentially flat top.
        height = np.where(height >= np.nanmax(height) - .08, height, np.nan)
    width, length = footprint(profile, variant)
    if footprint_mode == 'scaled':
        xs = xs * (18 / width)
        ys = ys * (18 / length)
        width = length = 18
    if size == '1.5u':
        ys = ys * 1.5
        length *= 1.5
    outside = height_solid(xs, ys, height, width, length)
    q = 16 if quick else 32
    # Keep the full four-millimetre housing travel clear, without cutting
    # through narrow top outlines such as Simple MX above the travel envelope.
    cavity = k.rounded_rect(14.2, 14.2, .4, q).extrude(4.22).translate((0, 0, -.02))
    body = outside - cavity
    # Reuse the kit's cross/plug geometry below z=5, then bridge to the roof.
    plug = k.build_cap('flat', '1u', 'any', clearance=clearance, quick=quick)
    plug = plug ^ Manifold.cylinder(4.8, 2.75, quality=q).translate((0, 0, .2))
    bridge = Manifold.cylinder(1.05, 2.75, quality=q).translate((0, 0, 4.99))
    cap = (body + plug + bridge).simplify(.01)
    top = cap ^ Manifold.cube((60, 80, 100)).translate((-30, -40, 6))
    return cap, top


def simple_cap(size, clearance, quick):
    return convert('simplemx', 'normal', 'original', clearance, quick, size)


def pocket(cap, top, size, shape, quick, flat=False):
    q = 16 if quick else 32
    shape = shape ^ k.rounded_rect(12.2, 21.2 if size == '1.5u' else 12.2, .8, q)
    if flat:
        cut = shape.extrude(10).translate((0, 0, cap.bounding_box()[5] - .6))
        inlay = cap ^ cut
    else:
        skin = cap - cap.translate((0, 0, -.6))
        inlay = cap ^ top ^ skin ^ shape.extrude(100).translate((0, 0, -1))
    body = cap - inlay
    parts = body.decompose()
    if len(parts) > 1:
        parts.sort(key=lambda part: part.volume(), reverse=True)
        if sum(part.volume() for part in parts[1:]) > 1e-6:
            raise ValueError('inlay pocket disconnects the cap body')
        body = parts[0]
    return body, inlay


def render_contact_sheet(path, examples):
    """Render converted meshes orthographically, using only numpy and stdlib PNG."""
    cell_w, cell_h, cols = 220, 180, 3
    rows = (len(examples)+cols-1)//cols
    rgb = np.full((rows*cell_h, cols*cell_w, 3), [239, 242, 243], dtype=np.uint8)
    right = np.array([.70710678, .70710678, 0])
    up = np.array([-.4, .4, .824621])
    toward = np.cross(right, up)
    light = np.array([-.4, -.3, .8660254])
    for index, (label, solid, underside) in enumerate(examples):
        mesh = k.trimesh_of(solid)
        if underside:
            mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        vertices = mesh.vertices
        projected = np.column_stack((vertices @ right, vertices @ up, vertices @ toward))
        projected[:, 0] = projected[:, 0]*5 + cell_w/2
        projected[:, 1] = cell_h*.64 - projected[:, 1]*5
        depth = np.full((cell_h, cell_w), -np.inf)
        image = np.full((cell_h, cell_w, 3), [239, 242, 243], dtype=np.uint8)
        triangles = projected[mesh.faces]
        normals = mesh.face_normals
        brightness = np.clip(.46 + .5*(normals @ light), .24, .96)
        colors = np.stack((brightness*72, brightness*143, brightness*158), axis=1).astype(np.uint8)
        for tri, color in zip(triangles, colors):
            xmin = max(0, int(np.floor(tri[:, 0].min())))
            xmax = min(cell_w-1, int(np.ceil(tri[:, 0].max())))
            ymin = max(0, int(np.floor(tri[:, 1].min())))
            ymax = min(cell_h-1, int(np.ceil(tri[:, 1].max())))
            if xmax < xmin or ymax < ymin:
                continue
            a, b, c = tri
            den = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den) < 1e-9:
                continue
            x = np.arange(xmin, xmax+1)[None, :] + .5
            y = np.arange(ymin, ymax+1)[:, None] + .5
            wa = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
            wb = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
            wc = 1-wa-wb
            z = wa*a[2] + wb*b[2] + wc*c[2]
            tile = depth[ymin:ymax+1, xmin:xmax+1]
            visible = (wa >= 0) & (wb >= 0) & (wc >= 0) & (z > tile)
            tile[visible] = z[visible]
            image[ymin:ymax+1, xmin:xmax+1][visible] = color
        # Label with the generator's segment font (no external font dependency).
        cursor = 8
        for char in label.upper():
            for stroke in k.FONT.get(char, []):
                for (x1,y1),(x2,y2) in zip(stroke, stroke[1:]):
                    n = max(2, int(max(abs(x2-x1), abs(y2-y1))*2))
                    px = np.rint(cursor + np.linspace(x1,x2,n)).astype(int)
                    py = np.rint(cell_h - 12 - np.linspace(y1,y2,n)).astype(int)
                    ok = (px>=0)&(px<cell_w)&(py>=0)&(py<cell_h)
                    image[py[ok], px[ok]] = [24, 42, 48]
            cursor += 6
        row, col = divmod(index, cols)
        rgb[row*cell_h:(row+1)*cell_h, col*cell_w:(col+1)*cell_w] = image
    def chunk(kind, payload):
        return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', zlib.crc32(kind+payload))
    raw = b''.join(b'\x00'+row.tobytes() for row in rgb)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', rgb.shape[1], rgb.shape[0], 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    path.write_bytes(png)


def build_local(build, args):
    root = build.ROOT / 'upstream'
    root.mkdir(parents=True, exist_ok=True)
    profiles = [dict(id=p, name=name, description=description, dished=dished, sculpted=sculpted,
                     source=SOURCES[p], local_only=True)
                for p,name,description,dished,sculpted in [
                    ('klp','KLP Lame','Perfil KLP convertido a MX.',True,True),
                    ('mugika','Mugika9','Perfil ergonómico convertido a MX.',True,True),
                    ('simplemx','Simple MX','Superficie Simple MX con base MX reconstruida.',False,False)]]
    positions = build.positions()
    manifest = dict(version=1, generated=datetime.now(timezone.utc).isoformat(), stem_clearance=args.clearance,
                    profiles=profiles, models=[], legends=[], kit=[], positions=positions)
    examples = []
    undersides = []
    variants = {
        'klp': [('r1','tilted'),('r2','normal'),('r3','tilted'),('thumb','thumb')],
        'mugika': [('r1','angled'),('r2','flat_fixed'),('r3','angled'),('thumb','thumb')],
    }
    def save(relative, obj):
        build.save_stl(root / relative, obj)
        return relative
    def add_model(profile, size, row, variant, mode, cap, top, extra=None):
        ident = f'{profile}-{size}-{row}-{mode}' + (f'-{extra}' if extra else '')
        source = SOURCES[profile]
        mesh = k.trimesh_of(cap)
        item = dict(id=ident, profile=profile, size=size, row=row, body=save(f'bodies/{ident}.stl', cap),
                    height_mm=round(float(mesh.extents[2]), 2), footprint=mode, variant=variant,
                    source=source, local_only=True)
        if extra:
            item['variant_role'] = extra
        if extra == 'homing':
            item['keys'] = ['L1-4', 'R1-1']
        manifest['models'].append(item)
        def add_legend(mark, shape, position=None, char=None):
            suffix = f'-{position["key"]}' if position else ''
            legend_id = f'{mark}-{ident}{suffix}'
            body, legend = pocket(cap, top, size, shape, args.quick, flat=(profile == 'simplemx'))
            if legend.is_empty() or legend.volume() < 1e-6:
                return
            body_file = save(f'legends/{legend_id}-body.stl', body)
            legend_file = save(f'legends/{legend_id}-inlay.stl', legend)
            manifest['legends'].append(dict(id=legend_id, model_id=ident, legend=mark, profile=profile, size=size, row=row,
                key=position['key'] if position else None, char=char, file=legend_file, body=body_file, technique='inlay',
                footprint=mode, source=source, local_only=True))
        for mark in ('orb', 'v'):
            add_legend(mark, k.legend_shape(mark, quick=args.quick))
        for pos in positions:
            if pos['size'] != size or (row != 'any' and row != pos['row']):
                continue
            if pos['zone'] == 'alpha':
                char = pos['label'].upper()
                add_legend('letter', k.legend_shape('letter', char, args.quick), pos, char)
        return item
    for profile, rows in variants.items():
        selected = [('1u', row, variant, None) for row, variant in rows] + [
                ('1.5u', 'thumb', 'thumb', None),
                ('1u', 'r2', 'normal_homing' if profile == 'klp' else 'home_fixed', 'homing')]
        if profile == 'klp':
            selected += [(size, 'thumb', variant, variant.replace('_', '-'))
                         for size in ('1u', '1.5u') for variant in ('saddle', 'saddle_tilted')]
        for size, row, variant, extra in selected:
            for mode in ('scaled','original'):
                cap, top = convert(profile, variant, mode, args.clearance, args.quick, size)
                if row == 'r3':
                    # The bottom row reuses the top-row tilted cap turned around, so its raised
                    # edge faces the user and the three rows form a U-shaped dish.
                    cap, top = cap.rotate((0, 0, 180)), top.rotate((0, 0, 180))
                add_model(profile, size, row, variant, mode, cap, top, extra)
                if mode == 'scaled' and ((row in ('r1','r2','thumb') and not extra) or extra in ('saddle', 'saddle-tilted') and size == '1u'):
                    examples.append((f'{profile} {size} {extra or row}', cap, False))
                if mode == 'scaled' and row == 'r2' and not extra:
                    undersides.append((f'{profile} bottom', cap, True))
    for size in ('1u', '1.5u'):
        cap, top = simple_cap(size, args.clearance, args.quick)
        add_model('simplemx', size, 'any', 'normal', 'original', cap, top)
        examples.append((f'SIMPLE {size}', cap, False))
        if size == '1u':
            undersides.append(('SIMPLE BOTTOM', cap, True))
    render_contact_sheet(root / 'contact-sheet.png', examples + undersides)
    (root / 'manifest.local.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(f"Built {len(manifest['models'])} local bodies and {len(manifest['legends'])} inlays in {root}")
