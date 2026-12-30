#!/usr/bin/env python3
"""Build printable Corne MX keycaps without a GUI or OpenSCAD."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'models'
spec = importlib.util.spec_from_file_location('keycaps', HERE / 'keycaps.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)


def positions():
    reference = HERE.parent / 'reference' / 'layout.json'
    if reference.is_file():
        layout = json.loads(reference.read_text(encoding='utf8'))
        return [dict(p, rot=p['rot_deg']) for p in layout['keys']]
    print(f'Warning: {reference} missing; using approximate legacy positions')
    return [dict(p, rot=0) for p in fallback_positions()]


def fallback_positions():
    # Physical key order and labels match layout.js; y grows toward the user.
    rows = [
        ['Tab','Q','W','E','R','T','Y','U','I','O','P','⌫'],
        ['Ctrl','A','S','D','F','G','H','J','K','L','Ñ','´'],
        ['⇧','Z','X','C','V','B','N','M',',','.','-','⇧'],
    ]
    stagger = [.375,.375,.125,0,.125,.25]
    out = []
    for row, labels in enumerate(rows):
        for side in ('L','R'):
            for col in range(6):
                index = col if side == 'L' else col + 6
                x = col if side == 'L' else col + 9
                y = row + stagger[col if side == 'L' else 5-col]
                zone = 'edge' if (side == 'L' and col == 0) or (side == 'R' and col == 5) else 'alpha'
                out.append(dict(key=f'{side}{row}-{col}', side=side, col=col, row=f'r{row+1}', x=x, y=y, size='1u', zone=zone, label=labels[index]))
    for side, xs, labels in [('L',[4,5,6],['⌘','Navegación','Space']), ('R',[8,9,10],['Enter','Sistema','⌥'])]:
        for col, (x, label) in enumerate(zip(xs, labels)):
            out.append(dict(key=f'{side}3-{col}', side=side, col=col, row='thumb', x=x, y=3.2 if x in (6,8) else 3.7, size='1.5u' if x in (6,8) else '1u', zone='thumb', label=label))
    return out


def save_stl(path, manifold):
    mesh = k.trimesh_of(manifold)
    if not mesh.is_watertight or mesh.volume <= 0:
        raise ValueError(f'invalid mesh: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(path, file_type='stl')


def make_3mf(path, kit):
    ns = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
    ET.register_namespace('', ns)
    model = ET.Element(f'{{{ns}}}model', {'unit':'millimeter', 'xml:lang':'es-CL'})
    resources = ET.SubElement(model, f'{{{ns}}}resources')
    build = ET.SubElement(model, f'{{{ns}}}build')
    next_id = 1
    for index, entry in enumerate(kit):
        component_ids = []
        for part in entry['parts']:
            mesh = __import__('trimesh').load_mesh(ROOT / part['file'], process=False)
            oid = next_id
            next_id += 1
            obj = ET.SubElement(resources, f'{{{ns}}}object', {'id':str(oid), 'type':'model', 'name':entry['id']+'-'+part['role']})
            geom = ET.SubElement(obj, f'{{{ns}}}mesh')
            verts = ET.SubElement(geom, f'{{{ns}}}vertices')
            for x,y,z in mesh.vertices:
                ET.SubElement(verts, f'{{{ns}}}vertex', {'x':f'{x:.5f}','y':f'{y:.5f}','z':f'{z:.5f}'})
            faces = ET.SubElement(geom, f'{{{ns}}}triangles')
            for a,b,c in mesh.faces:
                ET.SubElement(faces, f'{{{ns}}}triangle', {'v1':str(a),'v2':str(b),'v3':str(c)})
            component_ids.append(oid)
        group = next_id
        next_id += 1
        obj = ET.SubElement(resources, f'{{{ns}}}object', {'id':str(group), 'type':'model', 'name':entry['name']})
        components = ET.SubElement(obj, f'{{{ns}}}components')
        for oid in component_ids:
            ET.SubElement(components, f'{{{ns}}}component', {'objectid':str(oid)})
        x, y = (index % 4)*25, (index // 4)*34
        ET.SubElement(build, f'{{{ns}}}item', {'objectid':str(group), 'transform':f'1 0 0 0 1 0 0 0 1 {x} {y} 0'})
    content = b'''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'''
    rels = b'''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, 'w', ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', content)
        z.writestr('_rels/.rels', rels)
        z.writestr('3D/3dmodel.model', ET.tostring(model, encoding='utf-8', xml_declaration=True))


def build(args):
    ROOT.mkdir(parents=True, exist_ok=True)
    selected = [p for p in k.PROFILES if args.only is None or p == args.only]
    manifest = dict(version=1, generated=datetime.now(timezone.utc).isoformat(), stem_clearance=args.clearance,
        profiles=[dict(id=p, name=k.PROFILES[p][0], description=k.PROFILES[p][1], dished=k.PROFILES[p][2], sculpted=k.PROFILES[p][3]) for p in selected],
        models=[], legends=[], kit=[], positions=positions())
    reference = HERE.parent / 'reference' / 'layout.json'
    if reference.is_file():
        layout = json.loads(reference.read_text(encoding='utf8'))
        if layout.get('outline'):
            origin = layout['origin_mm']
            components = [dict(c, x=(c['x_mm']-origin[0])/19.05, y=(c['y_mm']-origin[1])/19.05)
                          for c in layout['components']]
            manifest['board'] = dict(outline=layout['outline'], components=components,
                                     stackup_mm=layout['stackup_mm'])
    caps = {}
    def getcap(profile, size, row, clearance=None):
        c = args.clearance if clearance is None else clearance
        key = (profile,size,row,c)
        if key not in caps:
            caps[key] = k.build_cap(profile,size,row,c,args.quick)
        return caps[key]
    def save(relative, obj):
        save_stl(ROOT / relative, obj)
        return relative
    def add_legend(profile, size, row, mark, shape, key=None, char=None):
        base = f'{profile}-{size}-{row}'
        suffix = f'-{key}' if key is not None else ''
        ident = f'{mark}-{base}{suffix}'
        cap = getcap(profile,size,row)
        body, inlay = k.pocket(cap, profile,size,row,shape,args.quick)
        if inlay.is_empty() or inlay.volume() < 1e-6:
            return None
        body_file = save(f'legends/{ident}-body.stl', body)
        legend_file = save(f'legends/{ident}-inlay.stl', inlay)
        manifest['legends'].append(dict(id=ident, legend=mark, profile=profile,size=size,row=row,key=key,char=char,file=legend_file,body=body_file,technique='inlay'))
        return body_file, legend_file
    for profile,size,row in k.variants():
        if profile not in selected:
            continue
        ident = f'{profile}-{size}-{row}'
        cap = getcap(profile,size,row)
        mesh = k.trimesh_of(cap)
        manifest['models'].append(dict(id=ident,profile=profile,size=size,row=row,body=save(f'bodies/{ident}.stl',cap),height_mm=round(float(mesh.extents[2]),2)))
        for mark in ('orb','v'):
            add_legend(profile,size,row,mark,k.legend_shape(mark,quick=args.quick))
        for pos in manifest['positions']:
            if pos['size'] != size or (row != 'any' and row != pos['row']):
                continue
            if pos['zone'] == 'alpha' and profile in ('flat','dsa') and size == '1u':
                char = pos['label'].upper()
                add_legend(profile,size,row,'letter',k.legend_shape('letter',char,args.quick),pos['key'],char)
    kit = manifest['kit']
    for clearance in (.05,.10,.15,.20):
        cap = getcap('flat','1u','any',clearance)
        text = f'{clearance:.2f}'
        marks = CrossSection()
        for i, char in enumerate(text):
            marks += k.legend_shape('letter',char,args.quick).scale(.46).translate(((i-1.5)*2.5,0))
        engraved = cap - marks.extrude(.35).translate((0,0,k.HEIGHT['flat']-.25))
        filename = save(f'kit/coupon-{text}.stl', engraved)
        kit.append(dict(id=f'ajuste-{text}',name=f'Ajuste MX {text} mm',purpose='Prueba el encaje en tu switch y elige la holgura que no quede ni suelta ni demasiado apretada.',parts=[dict(file=filename,role='coupon',suggested_color='#d8e3ed')]))
    orbcap = getcap('flat','1u','any')
    body, inlay = k.pocket(orbcap,'flat','1u','any',k.legend_shape('orb',quick=args.quick),args.quick)
    bodyfile = save('kit/orbe-body.stl',body)
    legendfile = save('kit/orbe-inlay.stl',inlay)
    kit.append(dict(id='orbe',name='Acento con orbe',purpose='Prueba el calce de la incrustación AMS y compara colores o filamento translúcido.',parts=[dict(file=bodyfile,role='body',suggested_color='#15253b'),dict(file=legendfile,role='legend',suggested_color='#00e5ff')]))
    kit.append(dict(id='alpha-dsa',name='Alfa DSA',purpose='Prueba la comodidad cóncava y el acabado superficial antes de imprimir las alfas.',parts=[dict(file=save('kit/alpha-dsa.stl',getcap('dsa','1u','any')),role='body',suggested_color='#d8e3ed')]))
    kit.append(dict(id='pulgar-15u',name='Pulgar plano 1,5u',purpose='Comprueba que la tecla larga cabe y resulta cómoda en el pulgar interior.',parts=[dict(file=save('kit/pulgar-15u.stl',getcap('flat','1.5u','any')),role='body',suggested_color='#d8e3ed')]))
    make_3mf(ROOT/'kit/kit.3mf',kit)
    if args.upstream:
        import types
        upstream_spec = importlib.util.spec_from_file_location('upstream', HERE / 'upstream.py')
        upstream = importlib.util.module_from_spec(upstream_spec)
        upstream_spec.loader.exec_module(upstream)
        upstream.build_local(types.SimpleNamespace(ROOT=ROOT, positions=positions, save_stl=save_stl), args)
    (ROOT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f"Built {len(manifest['models'])} bodies, {len(manifest['legends'])} inlays and {len(kit)} kit entries in {ROOT}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clearance',type=float,default=.10,help='MX cross width clearance in mm (default: 0.10)')
    parser.add_argument('--only',choices=list(k.PROFILES),help='generate only one profile (kit is always generated)')
    parser.add_argument('--quick',action='store_true',help='use fewer circular segments')
    parser.add_argument('--upstream', action=argparse.BooleanOptionalAction,
                        default=(HERE.parent / 'upstream').is_dir(),
                        help='generate the optional local upstream library (default: on when downloads exist)')
    args = parser.parse_args()
    if args.upstream and not (HERE.parent / 'upstream').is_dir():
        parser.error('--upstream requires keycaps/upstream')
    if not math.isfinite(args.clearance) or not 0 <= args.clearance <= .5:
        parser.error('--clearance must be between 0 and 0.5 mm')
    build(args)


if __name__ == '__main__':
    main()
