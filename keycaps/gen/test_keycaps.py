"""Geometry and generated-artifact checks for the keycap generator."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('keycaps', HERE / 'keycaps.py')
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
build_spec = importlib.util.spec_from_file_location('build', HERE / 'build.py')
b = importlib.util.module_from_spec(build_spec)
build_spec.loader.exec_module(b)


class GeometryTests(unittest.TestCase):
    def test_profiles_and_footprints(self):
        for profile, size, row in k.variants():
            with self.subTest(profile=profile, size=size, row=row):
                cap = k.build_cap(profile, size, row, quick=True)
                mesh = k.trimesh_of(cap)
                self.assertTrue(mesh.is_watertight)
                self.assertGreater(mesh.volume, 0)
                np.testing.assert_allclose(mesh.extents[:2], [18, 27 if size == '1.5u' else 18], atol=.2)
                self.assertAlmostEqual(mesh.bounds[0, 2], 0, delta=.01)
                for x, y in ((0, 0), (0, -3), (0, 3), (-3, 0), (3, 0)):
                    hits = cap.ray_cast((x, y, 20), (x, y, -1))
                    self.assertGreaterEqual(hits[0].position[2] - hits[1].position[2], 1.5)

    def test_cross_slot_width_and_depth(self):
        for clearance in (.05, .10, .15, .20):
            with self.subTest(clearance=clearance):
                cap = k.build_cap('flat', '1u', 'any', clearance=clearance, quick=True)
                section = cap.slice(2)
                # At x=1.5 the vertical cross arm ends at +/- half its width.
                testpoints = [[1.5, (1.25 + clearance) / 2 + d] for d in (-.02, .02)]
                self.assertEqual(section.winding_number(testpoints), [0, 1])
                # Arm length follows the proven Printables "Simple Cherry MX keycap" socket:
                # 4.10 mm at the default 0.10 mm clearance (4.0 + clearance).
                end = (4.0 + clearance) / 2
                self.assertEqual(section.winding_number([[end - .02, 0], [end + .02, 0], [0, end - .02], [0, end + .02]]), [0, 1, 0, 1])
                self.assertEqual(cap.slice(.1).winding_number([[0, 0]]), [0])
                self.assertEqual(cap.slice(4).winding_number([[0, 0]]), [0])

    def test_flat_cap_has_rounded_top_lip(self):
        cap = k.build_cap('flat', '1u', 'any', quick=True)
        top = cap.slice(8.49).bounds()
        just_below = cap.slice(8.35).bounds()
        self.assertGreater(just_below[2] - just_below[0], top[2] - top[0] + .14)
        self.assertAlmostEqual(top[2] - top[0], 12.7, delta=.08)

    def test_sculpted_rows_tilt_toward_and_away_from_user(self):
        for profile in ('sa', 'low'):
            for row, sign in [('r1', 1), ('r3', -1)]:
                cap = k.build_cap(profile, '1u', row, quick=True)
                heights = [cap.ray_cast((0, y, 20), (0, y, -1))[0].position[2] for y in (-3, 3)]
                self.assertGreater(sign * (heights[1] - heights[0]), .1, (profile, row, heights))

    def test_inlays_partition_flat_and_dished(self):
        for profile in ('flat', 'dsa', 'sa', 'low'):
            row = 'any' if profile in ('flat', 'dsa') else 'r2'
            cap = k.build_cap(profile, '1u', row, quick=True)
            for mark in ('orb', 'v', 'letter'):
                with self.subTest(profile=profile, mark=mark):
                    shape = k.legend_shape(mark, char='Ñ', quick=True)
                    body, inlay = k.pocket(cap, profile, '1u', row, shape, quick=True)
                    self.assertGreater(inlay.volume(), 0)
                    if profile == 'flat':
                        self.assertGreaterEqual(inlay.bounding_box()[2], k.HEIGHT['flat'] - .601)
                    self.assertTrue(k.trimesh_of(inlay).is_watertight)
                    self.assertTrue(k.trimesh_of(body).is_watertight)
                    self.assertLess((body ^ inlay).volume(), 1e-5)
                    self.assertAlmostEqual((body + inlay).volume(), cap.volume(), delta=1e-3)


class ManifestTests(unittest.TestCase):
    def test_manifest_positions_follow_official_layout(self):
        root = HERE.parent
        layout = json.loads((root / 'reference/layout.json').read_text(encoding='utf8'))
        manifest = json.loads((root / 'models/manifest.json').read_text(encoding='utf8'))
        official = {p['key']: p for p in layout['keys']}
        self.assertEqual(len(official), 42)
        self.assertEqual({p['key'] for p in manifest['positions']}, set(official))
        for p in manifest['positions']:
            expected = official[p['key']]
            with self.subTest(key=p['key']):
                self.assertAlmostEqual(p['x'], expected['x'], delta=.001)
                self.assertAlmostEqual(p['y'], expected['y'], delta=.001)
                self.assertEqual((p['x_mm'], p['y_mm']), (expected['x_mm'], expected['y_mm']))
                self.assertAlmostEqual(p['rot'], expected['rot_deg'], delta=.001)
                self.assertEqual((p['size'], p['zone']), (expected['size'], expected['zone']))
        self.assertTrue(any(abs(p['rot_deg']) > .01 for p in official.values() if p['zone'] == 'thumb'))

    def test_cli_rejects_invalid_clearance_without_writing(self):
        manifest = HERE.parent / 'models' / 'manifest.json'
        before = manifest.read_bytes()
        result = subprocess.run([sys.executable, '-I', '-B', str(HERE / 'build.py'), '--clearance', 'nan'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, '')
        self.assertIn('--clearance must be between 0 and 0.5 mm', result.stderr)
        self.assertEqual(before, manifest.read_bytes())

    def test_board_outline(self):
        manifest = json.loads((HERE.parent / 'models/manifest.json').read_text())
        layout = json.loads((HERE.parent / 'reference/layout.json').read_text())
        self.assertEqual(set(manifest['board']['outline']), {'L', 'R'})
        self.assertEqual(manifest['board']['stackup_mm'], layout['stackup_mm'])
        self.assertTrue(manifest['board']['components'])
        for side in ('L', 'R'):
            polygon = manifest['board']['outline'][side]
            self.assertGreater(len(polygon), 3)
            self.assertEqual(polygon[0], polygon[-1])
            self.assertEqual(len(polygon), len(layout['outline_mm'][side]))
            for (x, y), (x_mm, y_mm) in zip(polygon, layout['outline_mm'][side]):
                self.assertAlmostEqual(x * 19.05 + layout['origin_mm'][0], x_mm, delta=.01)
                self.assertAlmostEqual(y * 19.05 + layout['origin_mm'][1], y_mm, delta=.01)

    def test_generated_contract(self):
        root = HERE.parent / 'models'
        manifest = json.loads((root / 'manifest.json').read_text())
        self.assertEqual(manifest['version'], 1)
        self.assertEqual({entry['legend'] for entry in manifest['legends']}, {'orb', 'v', 'letter'})
        positions = manifest['positions']
        self.assertEqual(len(positions), 42)
        self.assertEqual(len({p['key'] for p in positions}), 42)
        self.assertEqual([sum(p['zone'] == z for p in positions) for z in ('alpha', 'edge', 'thumb')], [30, 6, 6])
        self.assertEqual(sum(p['size'] == '1.5u' for p in positions), 2)
        self.assertFalse(any('upstream/' in json.dumps(manifest[section]) for section in ('profiles', 'models', 'legends', 'kit')))
        for pos in positions:
            if pos['key'] in ('L3-2', 'R3-0'):
                self.assertEqual(pos['size'], '1.5u')
        for model in manifest['models']:
            self.assertTrue((root / model['body']).is_file(), model)
        for legend in manifest['legends']:
            self.assertTrue((root / legend['body']).is_file(), legend)
            self.assertTrue((root / legend['file']).is_file(), legend)
        for item in manifest['kit']:
            self.assertTrue(item['purpose'])
            for part in item['parts']:
                self.assertTrue((root / part['file']).is_file(), part)
        for profile in ('flat', 'dsa'):
            entries = [x for x in manifest['legends'] if x['profile'] == profile and x['legend'] == 'letter']
            self.assertEqual({x['key'] for x in entries}, {p['key'] for p in positions if p['zone'] == 'alpha'})
            labels = {p['key']: p['label'].upper() for p in positions}
            self.assertTrue(all(x['char'] == labels[x['key']] for x in entries))
        for entry in manifest['legends']:
            if entry['profile'] == 'flat':
                mesh = trimesh.load_mesh(root / entry['file'], process=False)
                self.assertGreaterEqual(mesh.bounds[0, 2], 7.899, entry['id'])
        for path in root.rglob('*.stl'):
            mesh = trimesh.load_mesh(path, process=False)
            mesh.merge_vertices()
            self.assertTrue(mesh.is_watertight, str(path))
            self.assertGreater(mesh.volume, 0, str(path))
        with ZipFile(root / 'kit/kit.3mf') as archive:
            xml = ET.fromstring(archive.read('3D/3dmodel.model'))
            ns = {'m': 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
            names = [o.get('name') for o in xml.findall('.//m:object', ns)]
            self.assertIn('orbe-body', names)
            self.assertIn('orbe-legend', names)
            self.assertEqual(len(xml.findall('.//m:build/m:item', ns)), 7)

    def test_exported_pockets_partition_originals(self):
        root = HERE.parent / 'models'
        manifest = json.loads((root / 'manifest.json').read_text())
        models = {m['id']: m for m in manifest['models']}
        def load(path):
            mesh = trimesh.load_mesh(root / path, process=False)
            mesh.merge_vertices()
            return Manifold(Mesh(np.asarray(mesh.vertices, dtype=np.float32), np.asarray(mesh.faces, dtype=np.uint32)))
        originals = {id_: load(model['body']) for id_, model in models.items()}
        for entry in manifest['legends']:
            with self.subTest(id=entry['id']):
                original = originals[f"{entry['profile']}-{entry['size']}-{entry['row']}"]
                body, inlay = load(entry['body']), load(entry['file'])
                self.assertLess((body ^ inlay).volume(), .001)
                union = body + inlay
                self.assertAlmostEqual(union.volume(), original.volume(), delta=.01)
                self.assertLess((union - original).volume() + (original - union).volume(), .01)


if __name__ == '__main__':
    unittest.main()
