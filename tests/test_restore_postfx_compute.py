import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from scripts.restore_postfx_compute import restore, verified_source
from scripts.restore_postfx_shaders import INCLUDES


class HistogramRecoveryTests(unittest.TestCase):
    def fixture(self, root):
        project = root/'project'
        old = project/'Assets/ComputeShader/EyeHistogram.asset'
        old.parent.mkdir(parents=True)
        old.write_text('%YAML 1.1\n--- !u!72 &7200000\nComputeShader:\n  m_Name: EyeHistogram\n')
        Path(str(old)+'.meta').write_text('fileFormatVersion: 2\nguid: '+ 'a'*32 +'\nNativeFormatImporter: {}\n')
        inc = project/INCLUDES
        inc.mkdir(parents=True)
        (inc/'Common.cginc').write_text('// common')
        (inc/'EyeAdaptation.cginc').write_text('#define HISTOGRAM_BINS 64\n#define HISTOGRAM_THREAD_X 16\n#define HISTOGRAM_THREAD_Y 16\n')
        return project, old

    def test_untrusted_bytecode_or_source_rejected(self):
        with self.assertRaises(ValueError): verified_source(b'not the official program')

    @patch('scripts.restore_postfx_compute.verified_source', return_value='#include "Common.cginc"\n#include "EyeAdaptation.cginc"\n#pragma kernel KEyeHistogram\n')
    def test_resource_lookup_guid_and_backup(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            original, meta = old.read_bytes(), Path(str(old)+'.meta').read_bytes()
            restore(project, root/'backup', b'fixture')
            output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
            self.assertFalse(old.exists())
            self.assertIn(INCLUDES+'Common.cginc', output.read_text())
            self.assertIn('guid: '+'a'*32, Path(str(output)+'.meta').read_text())
            self.assertIn('ComputeShaderImporter:', Path(str(output)+'.meta').read_text())
            self.assertEqual((root/'backup'/old.relative_to(project)).read_bytes(), original)
            self.assertEqual(Path(str(root/'backup'/old.relative_to(project))+'.meta').read_bytes(), meta)

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_unknown_file_id_or_conflict_fails_without_mutation(self, _):
        for mode in ('fileid', 'resource', 'include', 'duplicate', 'backup'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); project, old = self.fixture(root)
                if mode == 'fileid': old.write_text(old.read_text().replace('&7200000','&7200001'))
                elif mode == 'resource':
                    other = project/'Assets/Other/Resources/Shaders/EyeHistogram.compute'
                    other.parent.mkdir(parents=True); other.write_text('// existing')
                elif mode == 'include': (project/INCLUDES/'Common.cginc').unlink()
                elif mode == 'duplicate':
                    other = project/'Assets/Other/EyeHistogram.asset'
                    other.parent.mkdir(parents=True); other.write_bytes(old.read_bytes())
                else:
                    other = root/'backup'/old.relative_to(project)
                    other.parent.mkdir(parents=True); other.write_text('existing backup')
                original = old.read_bytes()
                with self.assertRaises(ValueError): restore(project, root/'backup', b'fixture')
                self.assertEqual(old.read_bytes(), original)
                self.assertTrue(Path(str(old)+'.meta').exists())

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_failure_after_original_unlink_restores_exact_original_and_meta(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            meta = Path(str(old)+'.meta')
            original, original_meta = old.read_bytes(), meta.read_bytes()
            unlink = Path.unlink
            def fail_original_meta(path, *args, **kwargs):
                if path == meta:
                    raise OSError('simulated original-meta unlink failure')
                return unlink(path, *args, **kwargs)
            with patch.object(Path, 'unlink', autospec=True, side_effect=fail_original_meta):
                with self.assertRaisesRegex(OSError, 'simulated original-meta'):
                    restore(project, root/'backup', b'fixture')
            self.assertEqual(old.read_bytes(), original)
            self.assertEqual(meta.read_bytes(), original_meta)
            output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
            self.assertFalse(output.exists())
            self.assertFalse(Path(str(output)+'.meta').exists())
            self.assertEqual((root/'backup'/old.relative_to(project)).read_bytes(), original)

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_symlink_original_is_rejected_before_backup(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            actual = root/'outside.asset'
            actual.write_bytes(old.read_bytes())
            old.unlink()
            old.symlink_to(actual)
            with self.assertRaisesRegex(ValueError, 'regular files'):
                restore(project, root/'backup', b'fixture')
            self.assertEqual(actual.read_bytes(), old.read_bytes())
            self.assertFalse((root/'backup').exists())




    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_redirected_output_include_and_backup_rejected(self, _):
        for mode in ('output_parent', 'output_leaf', 'output_meta_leaf',
                     'include_leaf', 'include_parent', 'backup_parent',
                     'project_alias', 'assets_alias'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                root = Path(temp); project, old = self.fixture(root)
                meta = Path(str(old)+'.meta')
                original, original_meta = old.read_bytes(), meta.read_bytes()
                outside = root/'outside'; outside.mkdir()
                marker = outside/'marker'; marker.write_bytes(b'unchanged')
                backup = root/'backup'
                output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
                inc = project/INCLUDES
                if mode == 'output_parent':
                    output.parent.parent.symlink_to(outside, target_is_directory=True)
                elif mode in ('output_leaf', 'output_meta_leaf'):
                    output.parent.mkdir(parents=True)
                    leaf = output if mode == 'output_leaf' else Path(str(output)+'.meta')
                    leaf.symlink_to(outside/'nonexistent')
                elif mode == 'include_leaf':
                    p = inc/'Common.cginc'
                    (outside/'include').write_bytes(p.read_bytes())
                    p.unlink(); p.symlink_to(outside/'include')
                elif mode == 'include_parent':
                    inc.rename(outside/'includes')
                    inc.symlink_to(outside/'includes', target_is_directory=True)
                elif mode == 'backup_parent':
                    backup.mkdir()
                    (backup/'Assets').symlink_to(outside, target_is_directory=True)
                elif mode == 'project_alias':
                    alias = root/'alias'; alias.symlink_to(project, target_is_directory=True)
                    project = alias
                else:
                    assets = project/'Assets'
                    assets.rename(outside/'assets')
                    assets.symlink_to(outside/'assets', target_is_directory=True)
                before = {p.relative_to(outside).as_posix():p.read_bytes()
                          for p in outside.rglob('*') if p.is_file()}
                with self.assertRaises(ValueError):
                    restore(project, backup, b'fixture')
                self.assertEqual(old.read_bytes(), original)
                self.assertEqual(meta.read_bytes(), original_meta)
                self.assertEqual({p.relative_to(outside).as_posix():p.read_bytes()
                                  for p in outside.rglob('*') if p.is_file()}, before)
                self.assertEqual(marker.read_bytes(), b'unchanged')

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_backup_second_create_failure_is_nonmutating(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            meta = Path(str(old)+'.meta')
            original, original_meta = old.read_bytes(), meta.read_bytes()
            backup = root/'backup'
            saved = backup/old.relative_to(project)
            saved_meta = Path(str(saved)+'.meta')
            open_original = Path.open
            def fail_backup(path, mode='r', *args, **kwargs):
                if path == saved_meta and mode == 'xb':
                    raise OSError('simulated backup create failure')
                return open_original(path, mode, *args, **kwargs)
            with patch.object(Path, 'open', autospec=True, side_effect=fail_backup):
                with self.assertRaisesRegex(OSError, 'simulated backup'):
                    restore(project, backup, b'fixture')
            self.assertEqual(old.read_bytes(), original)
            self.assertEqual(meta.read_bytes(), original_meta)
            self.assertFalse(saved.exists())
            self.assertFalse(saved_meta.exists())
            self.assertFalse((project/'Assets/RaftAndroid/Resources').exists())

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_late_output_meta_conflict_is_never_deleted(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            meta = Path(str(old)+'.meta')
            original, original_meta = old.read_bytes(), meta.read_bytes()
            output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
            output_meta = Path(str(output)+'.meta')
            open_original = Path.open
            def competing_writer(path, mode='r', *args, **kwargs):
                if path == output_meta and mode == 'xb':
                    with open_original(path, 'xb') as stream:
                        stream.write(b'late arrival')
                return open_original(path, mode, *args, **kwargs)
            with patch.object(Path, 'open', autospec=True, side_effect=competing_writer):
                with self.assertRaises(FileExistsError):
                    restore(project, root/'backup', b'fixture')
            self.assertEqual(old.read_bytes(), original)
            self.assertEqual(meta.read_bytes(), original_meta)
            self.assertFalse(output.exists())
            self.assertEqual(output_meta.read_bytes(), b'late arrival')
            self.assertEqual((root/'backup'/old.relative_to(project)).read_bytes(), original)

    @patch('scripts.restore_postfx_compute.verified_source', return_value='// source')
    def test_crlf_original_meta_preserved_in_backup(self, _):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); project, old = self.fixture(root)
            meta = Path(str(old)+'.meta')
            old.write_bytes(old.read_bytes().replace(b'\n', b'\r\n'))
            meta.write_bytes(meta.read_bytes().replace(b'\n', b'\r\n'))
            original, original_meta = old.read_bytes(), meta.read_bytes()
            restore(project, root/'backup', b'fixture')
            saved = root/'backup'/old.relative_to(project)
            self.assertEqual(saved.read_bytes(), original)
            self.assertEqual(Path(str(saved)+'.meta').read_bytes(), original_meta)
            output = project/'Assets/RaftAndroid/Resources/Shaders/EyeHistogram.compute'
            self.assertIn('guid: '+'a'*32, Path(str(output)+'.meta').read_text())


if __name__ == '__main__': unittest.main()
