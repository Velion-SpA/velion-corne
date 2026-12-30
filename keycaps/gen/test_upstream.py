"""Checks for the optional local, upstream-derived cap library."""
import importlib.util
import json
from pathlib import Path
import unittest

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / 'models'
UPSTREAM = HERE.parent / 'upstream'
LOCAL = MODELS / 'upstream'


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def manifold(path):
    mesh = trimesh.load_mesh(path, file_type='stl')
    return Manifold(Mesh(np.asarray(mesh.vertices, dtype=np.float32), np.asarray(mesh.faces, dtype=np.uint32)))


class PublicManifestTests(unittest.TestCase):
    def test_no_local_references(self):
        public = json.loads((MODELS / 'manifest.json').read_text(encoding='utf8'))
        self.assertNotIn('upstream/', json.dumps(public))
        for collection in ('profiles', 'models', 'legends', 'kit'):
            self.assertFalse(any(entry.get('local_only') for entry in public[collection]))


@unittest.skipUnless(UPSTREAM.is_dir(), 'keycaps/upstream is absent; optional local conversion skipped')
class UpstreamTests(unittest.TestCase):
    def test_source_catalog_and_mesh_loading(self):
        u = load_module('upstream', HERE / 'upstream.py')
        expected = {'klp': ('braindefender', 'CC BY-SA 4.0', 8),
                    'mugika': ('mugika9', 'CC BY-NC 4.0', 4),
                    'simplemx': ('3dNerdcave', 'CC BY 4.0', 1)}
        for profile, (author, license_name, count) in expected.items():
            with self.subTest(profile=profile):
                self.assertEqual(u.SOURCES[profile]['author'], author)
                self.assertEqual(u.SOURCES[profile]['license'], license_name)
                self.assertEqual(len(u.FILES[profile]), count)
                for variant in u.FILES[profile]:
                    mesh = u.source_mesh(profile, variant)
                    self.assertIsInstance(mesh, trimesh.Trimesh)
                    self.assertGreater(len(mesh.faces), 0)
                    self.assertTrue(np.isfinite(mesh.vertices).all())
        with self.assertRaises(ValueError):
            u.source_mesh('klp', '../../somewhere')

    def test_heightmap_matches_highest_source_ray(self):
        u = load_module('upstream', HERE / 'upstream.py')
        for profile, variant in [('klp', 'normal'), ('klp', 'saddle_tilted'),
                                 ('mugika', 'flat_fixed'), ('mugika', 'thumb')]:
            with self.subTest(profile=profile, variant=variant):
                mesh = u.oriented_mesh(profile, variant)
                xs, ys, heights = u.top_heightmap(mesh, spacing=.4)
                self.assertGreater(np.isfinite(heights).sum(), 500)
                yi, xi = np.where(np.isfinite(heights))
                pick = np.linspace(0, len(xi) - 1, min(60, len(xi)), dtype=int)
                origins = np.column_stack((xs[xi[pick]], ys[yi[pick]],
                                           np.full(len(pick), mesh.bounds[1, 2] + 1)))
                hits, rays, _ = mesh.ray.intersects_location(origins, np.tile([0., 0., -1.], (len(pick), 1)))
                highest = np.full(len(pick), -np.inf)
                np.maximum.at(highest, rays, hits[:, 2])
                np.testing.assert_allclose(heights[yi[pick], xi[pick]], highest, atol=.001)

    def test_conversion_geometry_and_surface(self):
        u = load_module('upstream', HERE / 'upstream.py')
        for profile, variant in [('klp', 'normal'), ('klp', 'tilted'), ('klp', 'normal_homing'),
                                 ('klp', 'thumb'), ('klp', 'saddle'), ('mugika', 'flat_fixed'),
                                 ('mugika', 'home_fixed'), ('mugika', 'angled'), ('mugika', 'thumb'),
                                 ('simplemx', 'normal')]:
            for footprint in ('original', 'scaled'):
                with self.subTest(profile=profile, variant=variant, footprint=footprint):
                    cap, slab = u.convert(profile, variant, footprint, .1, quick=True)
                    mesh = u.k.trimesh_of(cap)
                    self.assertTrue(mesh.is_watertight)
                    self.assertEqual(len(mesh.split()), 1)
                    self.assertAlmostEqual(mesh.bounds[0, 2], 0, delta=.01)
                    if footprint == 'scaled':
                        np.testing.assert_allclose(mesh.extents[:2], [18, 18], atol=.15)
                    else:
                        np.testing.assert_allclose(mesh.extents[:2], u.footprint(profile, variant), atol=.15)
                    self.assertEqual(cap.slice(2).winding_number([[1.5, .655], [1.5, .695]]), [0, 1])
                    self.assertLess((slab - cap).volume(), .001)
                    self.assertGreater(slab.volume(), 0)
                    for z in (.5, 2., 3.99):
                        self.assertEqual(cap.slice(z).winding_number([[6.9, 6.9], [6.9, 0], [0, 6.9]]), [0, 0, 0])
                    # A continuous wall surrounds the full-travel housing clearance.
                    self.assertEqual(cap.slice(3.99).winding_number([[7.4, 0], [0, 7.4], [7.4, 7.4], [-7.4, -7.4]]), [1, 1, 1, 1])

    def test_loft_has_no_vertical_slab_step(self):
        u = load_module('upstream', HERE / 'upstream.py')
        for profile, variant in [('klp', 'normal'), ('mugika', 'flat_fixed'), ('simplemx', 'normal')]:
            with self.subTest(profile=profile):
                cap, _ = u.convert(profile, variant, 'scaled', quick=True)
                lower = np.array(cap.slice(6.1).bounds())
                upper = np.array(cap.slice(6.5).bounds())
                self.assertGreater(np.max(np.abs(lower - upper)), .01)

    def test_simple_orb_export_is_watertight(self):
        u = load_module('upstream', HERE / 'upstream.py')
        cap, top = u.simple_cap('1u', .1, False)
        body, legend = u.pocket(cap, top, '1u', u.k.legend_shape('orb'), False, flat=True)
        for part in (body, legend):
            mesh = u.k.trimesh_of(part)
            mesh.merge_vertices()
            counts = np.bincount(mesh.edges_unique_inverse)
            bad = mesh.edges_unique[counts > 2]
            self.assertTrue(mesh.is_watertight, (int((counts == 1).sum()), int((counts > 2).sum()), mesh.vertices[bad].round(4).tolist()))
        self.assertAlmostEqual((body + legend).volume(), cap.volume(), delta=.01)

    def test_pocket_keeps_body_connected(self):
        u = load_module('upstream', HERE / 'upstream.py')
        cap, top = u.convert('klp', 'tilted', 'original', quick=False)
        body, legend = u.pocket(cap, top, '1u', u.k.legend_shape('letter', 'V'), False)
        mesh = u.k.trimesh_of(body)
        mesh.merge_vertices()
        pieces = mesh.split()
        self.assertEqual(len(pieces), 1, [p.volume for p in pieces])
        self.assertLess((body ^ legend).volume(), .001)
        self.assertAlmostEqual((body + legend).volume(), cap.volume(), delta=.01)

    def test_sampled_surface_preserved(self):
        u = load_module('upstream', HERE / 'upstream.py')
        for profile, variant in [('klp', 'normal'), ('klp', 'tilted'), ('klp', 'normal_homing'),
                                 ('klp', 'thumb'), ('klp', 'saddle'), ('klp', 'saddle_tilted'),
                                 ('mugika', 'flat_fixed'), ('mugika', 'home_fixed'), ('mugika', 'angled'),
                                 ('mugika', 'thumb'), ('simplemx', 'normal')]:
            with self.subTest(profile=profile, variant=variant):
                cap, _ = u.convert(profile, variant, 'original', .1, quick=False)
                xs, ys, height = u.sampled(profile, variant, .1)
                offsets = []
                for y in np.linspace(-5., 5., 11):
                    for x in np.linspace(-5., 5., 11):
                        ix, iy = np.argmin(abs(xs-x)), np.argmin(abs(ys-y))
                        if not np.isfinite(height[iy, ix]):
                            continue
                        hits = cap.ray_cast((float(xs[ix]), float(ys[iy]), 100), (float(xs[ix]), float(ys[iy]), -1))
                        self.assertTrue(hits)
                        offsets.append(hits[0].position[2] - height[iy, ix])
                self.assertGreaterEqual(len(offsets), 100)
                self.assertLess(max(offsets) - min(offsets), .05, (profile, variant, min(offsets), max(offsets)))

    def test_rows_form_a_u_shaped_dish(self):
        # Top row rises toward the back (+Y), bottom row toward the user (-Y).
        data = json.loads((LOCAL / 'manifest.local.json').read_text(encoding='utf8'))
        def raised_side(model):
            mesh = trimesh.load(LOCAL / model['body'], force='mesh')
            top = mesh.vertices[mesh.vertices[:, 2] > mesh.vertices[:, 2].max() - 1.0]
            return float(np.mean(top[:, 1]))
        for profile in ('klp', 'mugika'):
            rows = {m['row']: m for m in data['models']
                    if m['profile'] == profile and m['size'] == '1u' and m['footprint'] == 'scaled'
                    and m['row'] in ('r1', 'r3') and not m.get('variant_role')}
            self.assertGreater(raised_side(rows['r1']), 1.0, profile)
            self.assertLess(raised_side(rows['r3']), -1.0, profile)

    def test_local_manifest_files_and_licenses(self):
        data = json.loads((LOCAL / 'manifest.local.json').read_text(encoding='utf8'))
        self.assertEqual(data['version'], 1)
        self.assertEqual({p['id'] for p in data['profiles']}, {'klp', 'mugika', 'simplemx'})
        models = {m['id']: m for m in data['models']}
        self.assertTrue(models)
        self.assertTrue(data['legends'])
        # Budget for the converted library only; keycaps/models/upstream/marble has its own outputs.
        library = [p for p in LOCAL.rglob('*') if p.is_file() and 'marble' not in p.relative_to(LOCAL).parts]
        self.assertLessEqual(sum(p.stat().st_size for p in library), 150 * 1024 * 1024)
        for profile, variant in [('klp', 'normal_homing'), ('mugika', 'home_fixed')]:
            homing = [m for m in models.values() if m['profile'] == profile and m['variant'] == variant]
            self.assertTrue(homing)
            self.assertTrue(all(set(m['keys']) == {'L1-4', 'R1-1'} for m in homing))
        for variant in ('saddle', 'saddle_tilted'):
            self.assertTrue(any(m['profile'] == 'klp' and m['row'] == 'thumb' and m['variant'] == variant for m in models.values()))
        for collection in ('profiles', 'models', 'legends'):
            for entry in data[collection]:
                self.assertIs(entry['local_only'], True)
                self.assertEqual(set(entry['source']), {'model', 'author', 'license', 'url'})
                self.assertIn(entry['source']['license'], {'CC BY 4.0', 'CC BY-NC 4.0', 'CC BY-SA 4.0'})
                self.assertEqual(entry['source']['author'], {'klp': 'braindefender', 'mugika': 'mugika9', 'simplemx': '3dNerdcave'}[entry.get('profile', entry.get('id'))])
                for key in ('body', 'file'):
                    if key in entry:
                        path = (LOCAL / entry[key]).resolve()
                        self.assertTrue(path.is_relative_to(LOCAL.resolve()))
                        mesh = trimesh.load_mesh(path, file_type='stl')
                        edge_counts = np.bincount(mesh.edges_unique_inverse)
                        self.assertTrue(mesh.is_watertight, (entry.get('id'), key, int((edge_counts == 1).sum()), int((edge_counts > 2).sum())))
                        self.assertGreater(mesh.volume, 0)
                        if key == 'body':
                            pieces = mesh.split()
                            self.assertEqual(len(pieces), 1, (entry.get('id'), [(round(p.volume, 7), p.bounds.round(3).tolist()) for p in pieces]))
        self.assertTrue({'orb', 'v', 'letter'} <= {e['legend'] for e in data['legends']})
        for entry in data['legends']:
            base = manifold(LOCAL / models[entry['model_id']]['body'])
            body = manifold(LOCAL / entry['body'])
            legend = manifold(LOCAL / entry['file'])
            self.assertLess((body ^ legend).volume(), .001)
            self.assertAlmostEqual((body + legend).volume(), base.volume(), delta=.01)


if __name__ == '__main__':
    unittest.main()
