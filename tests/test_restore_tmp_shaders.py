from pathlib import Path
import tempfile
import unittest
from scripts.restore_tmp_shaders import restore,rewrite_includes,ROOT,generated_vendor_shader_meta

class ShaderTests(unittest.TestCase):
    def fixture(self,root,name='TextMeshPro/Distance Field'):
        target=root/'project/Assets/Shader/font.shader';target.parent.mkdir(parents=True)
        target.write_text('Shader "'+name+'" { SubShader { Pass {} } }')
        Path(str(target)+'.meta').write_bytes(b'guid: abcdef0123456789abcdef0123456789\n')
        return target
    def test_real_program_replaces_placeholder_with_same_guid_and_backup(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=self.fixture(root);original=target.read_bytes();meta=Path(str(target)+'.meta').read_bytes()
            shader='Shader "TextMeshPro/Distance Field" {\n#include "TMPro.cginc"\n}'
            restore(root/'project',root/'backup',{'TextMeshPro/Distance Field':shader},{'TMPro.cginc':'#include "UnityCG.cginc"'},b'notice')
            self.assertEqual(Path(str(target)+'.meta').read_bytes(),meta)
            self.assertEqual((root/'backup/Shader/font.shader').read_bytes(),original)
            self.assertIn(ROOT+'TMPro.cginc',target.read_text())
            self.assertEqual((root/'project'/ROOT/'LICENSE.md').read_bytes(),b'notice')
    def test_unknown_shader_refuses_without_modifying(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=self.fixture(root,'TextMeshPro/Unknown');original=target.read_bytes()
            with self.assertRaises(ValueError):restore(root/'project',root/'backup',{}, {},b'notice')
            self.assertEqual(target.read_bytes(),original)
    def test_only_vendor_local_includes_relocated(self):
        s='#include "UnityCG.cginc"\n#include "TMPro.cginc"'
        out=rewrite_includes(s,{'TMPro.cginc':'x'})
        self.assertIn('#include "UnityCG.cginc"',out)
        self.assertIn(ROOT+'TMPro.cginc',out)

    def test_missing_vendor_fallback_is_added_without_changing_original_guid(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);target=self.fixture(root);meta=Path(str(target)+'.meta').read_bytes()
            shaders={'TextMeshPro/Distance Field':'Shader "TextMeshPro/Distance Field" { Fallback "TextMeshPro/Mobile/Distance Field" }',
                     'TextMeshPro/Mobile/Distance Field':'Shader "TextMeshPro/Mobile/Distance Field" { SubShader { Pass {} } }'}
            restore(root/'project',root/'backup',shaders,{},b'notice')
            added=list((root/'project'/ROOT).glob('*.shader'))
            self.assertEqual(len(added),1)
            self.assertIn('Shader "TextMeshPro/Mobile/Distance Field"',added[0].read_text())
            generated_guid, generated_meta = generated_vendor_shader_meta('TextMeshPro/Mobile/Distance Field', ROOT)
            self.assertEqual(Path(str(added[0])+'.meta').read_bytes(), generated_meta)
            self.assertIn(('guid: ' + generated_guid).encode(), generated_meta)
            self.assertEqual(Path(str(target)+'.meta').read_bytes(),meta)


from unittest.mock import patch


class VendorByteReceipts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / 'project'
        self.backup = self.root / 'backup'
        folder = self.project / 'Assets/Shaders'
        folder.mkdir(parents=True)
        self.targets = []
        self.shaders = {}
        self.originals = {}
        for i, name in enumerate(('TextMeshPro/Fixture A', 'TextMeshPro/Fixture B')):
            target = folder / f'fixture{i}.shader'
            original = b'\xef\xbb\xbf' + ('Shader "' + name + '" { SubShader { Pass {} } }\r\n').encode()
            meta = ('guid: ' + str(i+1)*32 + '\r\n').encode()
            target.write_bytes(original)
            Path(str(target) + '.meta').write_bytes(meta)
            self.targets.append(target)
            self.originals[target] = (original, meta)
            self.shaders[name] = 'Shader "' + name + '" {\r\n#include "Fixture.cginc"\r\n}\r\n'
        self.includes = {'Fixture.cginc': '// authored include\r\n'}
        self.dep = self.project / ROOT / 'Fixture.cginc'
        self.notice = self.project / ROOT / 'LICENSE.md'
        self.extra = self.project / 'Assets/StreamingAssets/fixture-license.txt'
        self.extra_payload = b'authored extra notice\r\n'

    def run_restore(self):
        return restore(self.project, self.backup, self.shaders, self.includes,
                       b'authored notice\r\n', extra_additions={self.extra.relative_to(self.project).as_posix():self.extra_payload})

    def assert_originals(self):
        for path, (original, meta) in self.originals.items():
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(Path(str(path) + '.meta').read_bytes(), meta)

    def assert_no_new_dependencies(self):
        for path in (self.dep, self.notice, self.extra):
            self.assertFalse(path.exists())

    def assert_complete_backup(self):
        for path, (original, meta) in self.originals.items():
            stored = self.backup / path.relative_to(self.project / 'Assets')
            self.assertEqual(stored.read_bytes(), original)
            self.assertEqual(Path(str(stored) + '.meta').read_bytes(), meta)

    def test_exact_bytes_success_with_existing_dependency(self):
        self.dep.parent.mkdir(parents=True)
        self.dep.write_bytes(self.includes['Fixture.cginc'].encode())
        self.assertEqual(self.run_restore(), 2)
        self.assert_complete_backup()
        for path, name in zip(self.targets, self.shaders):
            self.assertEqual(path.read_bytes(), rewrite_includes(self.shaders[name], self.includes).encode())
            self.assertEqual(Path(str(path) + '.meta').read_bytes(), self.originals[path][1])
        self.assertEqual(self.dep.read_bytes(), self.includes['Fixture.cginc'].encode())
        self.assertEqual(self.extra.read_bytes(), self.extra_payload)

    def _backup_short(self, suffix):
        broken = self.backup / ('Shaders/fixture1.shader' + suffix)
        original_write = Path.write_bytes
        def short(path, data):
            if path == broken:
                original_write(path, data[:-1])
                return len(data)  # false success, not just a short return count
            return original_write(path, data)
        with patch.object(Path, 'write_bytes', short):
            with self.assertRaisesRegex(OSError, 'backup byte verification'):
                self.run_restore()
        self.assert_originals()
        self.assertFalse(self.backup.exists())
        self.assert_no_new_dependencies()

    def test_silent_short_shader_backup_is_rejected(self):
        self._backup_short('')

    def test_silent_short_meta_backup_is_rejected(self):
        self._backup_short('.meta')

    def test_silent_short_dependency_is_rejected(self):
        real_open, broken = Path.open, self.extra
        class ShortWriter:
            def __enter__(self):
                self.stream = real_open(broken, 'xb')
                return self
            def write(self, data):
                self.stream.write(data[:-1])
                return len(data)
            def __exit__(self, *args):
                self.stream.close()
                return False
        def injected(path, mode='r', *args, **kwargs):
            if path == broken and mode == 'xb':
                return ShortWriter()
            return real_open(path, mode, *args, **kwargs)
        with patch.object(Path, 'open', injected):
            with self.assertRaisesRegex(OSError, 'dependency byte verification'):
                self.run_restore()
        self.assert_originals()
        self.assert_no_new_dependencies()
        self.assert_complete_backup()

    def test_silent_short_second_shader_restores_both_and_preserves_existing_dependency(self):
        self.dep.parent.mkdir(parents=True)
        self.dep.write_bytes(self.includes['Fixture.cginc'].encode())
        real_write = Path.write_text
        broken = self.targets[1]
        def injected(path, data, *args, **kwargs):
            if path == broken:
                real_write(path, data[:-1], *args, **kwargs)
                return len(data)
            return real_write(path, data, *args, **kwargs)
        with patch.object(Path, 'write_text', injected):
            with self.assertRaisesRegex(OSError, 'shader byte verification'):
                self.run_restore()
        self.assert_originals()
        self.assert_complete_backup()
        self.assertEqual(self.dep.read_bytes(), self.includes['Fixture.cginc'].encode())
        self.assertFalse(self.notice.exists())
        self.assertFalse(self.extra.exists())

    def test_silent_short_rollback_reports_incomplete_and_retains_exact_backup(self):
        real_text, real_bytes = Path.write_text, Path.write_bytes
        first, second = self.targets
        def fail_second(path, data, *args, **kwargs):
            if path == second:
                raise OSError('authored publication failure')
            return real_text(path, data, *args, **kwargs)
        def short_rollback(path, data):
            if path == first:
                real_bytes(path, data[:-1])
                return len(data)
            return real_bytes(path, data)
        with patch.object(Path, 'write_text', fail_second), patch.object(Path, 'write_bytes', short_rollback):
            with self.assertRaisesRegex(RuntimeError, 'rollback incomplete'):
                self.run_restore()
        self.assert_complete_backup()
        self.assert_no_new_dependencies()
        self.assertNotEqual(first.read_bytes(), self.originals[first][0])
        self.assertEqual(second.read_bytes(), self.originals[second][0])
        for path, (_, meta) in self.originals.items():
            self.assertEqual(Path(str(path) + '.meta').read_bytes(), meta)

