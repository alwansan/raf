"""Authored bytes only: exercise the real case10 rejoin measurement chain.
No Unity, Android, original assets or GPU. Repo CLI uses normal imports.
"""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

NAMES = ('A', 'B', 'A_rollback')
SIZE = 128
FRAME = SIZE * SIZE * 4
BACKGROUNDS = ('black', 'white')
FLAGS = ('bundle_sha_exact', 'scene_path_exact', 'scene_loaded', 'geometry_counts_exact',
         'active_layer_exact', 'world_matrix_within_tolerance', 'bounds_exact',
         'material_partition_exact', 'shader_partition_exact', 'bindings_stable', 'scene_unloaded')
TRANSPORT = ('process_exit_observed', 'clean_exit', 'four_input_byte_comparisons',
             'layer_disabled_exact', 'raster_pulled')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def write(root, name, value):
    (root / name).write_text(json.dumps(value, sort_keys=True) + '\n')


def fixture(root, mode, measure):
    root.mkdir()
    p = dict(run_id='local-1', case_index=10, diagnostic_camera_mode=mode, depth=10,
             arms=[dict(name=n, normal_native=False, textures=[{}, {}, {}],
                        materials=[dict(slots=[dict(texture=t) for t in (0, 1, 2, 0, -1)])])
                   for n in NAMES])
    arms, frames = [], []
    for n in NAMES:
        arm = dict(name=n, hierarchy_depth=10, shader_names_exact=1, shader_supported_rows=1,
                   keyword_rows_exact=1, exposed_slot_rows=5, uv_exact=5, nonnull_exact=4,
                   null_exact=1, texture_partition=3, texture_shapes_exact=3,
                   scene_valid_before=True, scene_loaded_before=True, scene_active_exact=True,
                   scene_already_active=True, scene_activation_attempted=False,
                   scene_activation_returned_true=False, camera_bounds_inside_frustum_views=2,
                   camera_pose_exact_views=2, **{k: True for k in FLAGS})
        arm['views'] = []
        for v in (0, 1):
            fs = []
            for bg in BACKGROUNDS:
                clear = bytes((0, 0, 0, 255) if bg == 'black' else (255, 255, 255, 255)) * (SIZE * SIZE)
                draw = clear
                if mode:
                    # An exact opaque white baseline. B is colored in view 0,
                    # black in view 1, so black-on-black alone is insufficient.
                    c = (255, 255, 255, 255) if n != 'B' else ((32, 96, 48, 255) if v == 0 else (0, 0, 0, 255))
                    draw = bytes(c) + clear[4:]
                for label, b in zip(('empty0', 'draw', 'repeat', 'empty1'), (clear, draw, draw, clear), strict=True):
                    frames.append(b)
                    fs.append(dict(label=bg + '_' + label, bytes=FRAME, sha256=digest(b)))
            arm['views'].append(dict(view=v, frames=fs))
        arms.append(arm)
    raw = b''.join(frames)
    write(root, 'input.json', p)
    r = dict(run_id=p['run_id'], case_index=10, diagnostic_camera_mode=mode,
             input_sha256=digest((root / 'input.json').read_bytes()), status='OBSERVED', phase='complete',
             unity_version='2021.3.45f2', guest_api=30, backend='Vulkan', device_family='lavapipe',
             graphics_multi_threaded=False, android_player=True, linear=True, all_bundles_unloaded=True,
             width=SIZE, height=SIZE, arms=arms)
    write(root, 'receipt.json', r)
    g = dict(run_id=p['run_id'], apk_sha256='a' * 64, android_api=30, requested_gpu='lavapipe',
             **{k: True for k in TRANSPORT})
    write(root, 'guest-safe.json', g)
    write(root, 'boot-diagnostic-safe.json', dict(apk_sha256='a' * 64, exit=0))
    (root / 'traced-raster.rgba').write_bytes(raw)
    s = dict(run_id=p['run_id'], case_index=10, diagnostic_camera_mode=mode, views=measure(arms, raw))
    return p, r, s, raw


def run(rejoin, same_apk, measure, check_arm):
    class Controls(unittest.TestCase):
        def setUp(self):
            self.tmp = tempfile.TemporaryDirectory()
            self.addCleanup(self.tmp.cleanup)
            self.root = Path(self.tmp.name) / 'mode0'
            self.p, self.r, self.s, self.raw = fixture(self.root, 0, measure)

        def gate(self):
            return rejoin(self.root, self.p, self.s, 'local-1', 0, measure=measure, check_arm=check_arm)

        def test_two_modes(self):
            root = self.root.parent / 'mode1'
            p, _, s, _ = fixture(root, 1, measure)
            same_apk(self.gate(), rejoin(root, p, s, 'local-1', 1, measure=measure, check_arm=check_arm))
            for row in self.s['views']:
                self.assertEqual(row['classification'], 'EMPTY_CONTRIBUTION_ARM')
                self.assertEqual((row['coverage']['baseline_union'], row['coverage']['candidate_union']), (0, 0))
            a, b = s['views']
            self.assertEqual(a['classification'], 'WHITE_TO_CHROMATIC_WITH_STABLE_COLOR_CONTRIBUTION')
            self.assertEqual(a['coverage']['baseline_white_to_candidate_chromatic_same_pixel'], 1)
            self.assertEqual(b['coverage']['baseline_white_to_candidate_black_same_pixel'], 1)
            self.assertEqual(b['coverage']['candidate_black_on_black_recovered'], 1)
            self.assertEqual(b['candidate']['chromatic'], 0)

        def test_mutated_pixel(self):
            raw = bytearray(self.raw); raw[FRAME] ^= 1
            (self.root / 'traced-raster.rgba').write_bytes(raw)
            with self.assertRaises(ValueError): self.gate()

        def test_rehashed_rollback_drift(self):
            raw = bytearray(self.raw)
            for i in (33, 34):
                raw[i * FRAME] = 255
                self.r['arms'][2]['views'][0]['frames'][i - 32]['sha256'] = digest(raw[i * FRAME:(i + 1) * FRAME])
            write(self.root, 'receipt.json', self.r)
            (self.root / 'traced-raster.rgba').write_bytes(raw)
            with self.assertRaises(ValueError): self.gate()

        def test_false_summary(self):
            self.s['views'][0]['coverage']['candidate_union'] = 1
            with self.assertRaises(ValueError): self.gate()

        def test_binding_drift(self):
            self.r['arms'][1]['texture_partition'] = 2
            write(self.root, 'receipt.json', self.r)
            with self.assertRaises(ValueError): self.gate()

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Controls))
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    from tools.white_mesh_batch import wm02_case10_receipt_rejoin as rejoin
    from tools.white_mesh_batch import wm02_active_guest_transport as guest
    raise SystemExit(run(rejoin.rejoin, rejoin.same_apk, guest.raster.measure, guest.check_arm))
