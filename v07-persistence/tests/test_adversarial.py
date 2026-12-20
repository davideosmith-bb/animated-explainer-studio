"""Independent adversarial tests for Creative Studio v0.7 RC1 persistence/studio.py.
Written by the integrating host (not shipped by the package author). Each test documents
expected behaviour; tests named *_known_gap assert the CURRENT behaviour of a documented gap."""
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path

STUDIO = Path(os.environ.get('STUDIO_DIR', Path(__file__).resolve().parents[1] / 'persistence'))
sys.path.insert(0, str(STUDIO))
import studio  # noqa: E402

META = {'title': 't', 'harness': 'RC3', 'host': 'h', 'entrypoint': 'render.py', 'intent': 'i', 'status': 'draft', 'qa': {}}


class Adversarial(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.src = self.root / 'src'; self.src.mkdir(); self.repo = self.root / 'repo'
        for n, v in [('README.md', 'r'), ('HANDOFF.md', 'h'), ('render.py', 'print(1)')]:
            (self.src / n).write_text(v)
        (self.src / 'Deliverables').mkdir()
        (self.src / 'Deliverables/a.bin').write_bytes(os.urandom(25))
        shutil.copy(self.src / 'Deliverables/a.bin', self.src / 'Deliverables/b.bin')  # identical content
        (self.src / 'empty.txt').write_bytes(b'')
        (self.src / 'exact.bin').write_bytes(b'x' * 10)

    def tearDown(self): self.tmp.cleanup()

    def snap(self, limit=10, version='v1', meta=None):
        return studio.snapshot(self.repo, self.src, 'P', version, meta or META, limit)

    def _rewrite_manifest(self, s, m):
        studio.write(s / 'manifest.json', m)
        studio.write(s / 'COMMITTED.json', {'manifest_sha256': studio.digest(s / 'manifest.json'), 'created': 'x'})

    def test_boundary_sizes_and_roles(self):
        m = studio.verify(self.snap())
        by = {r['path']: r for r in m['files']}
        self.assertEqual(by['exact.bin']['storage'], 'whole')      # size == limit -> whole
        self.assertEqual(by['empty.txt']['storage'], 'whole')      # zero-byte file
        self.assertEqual(by['Deliverables/a.bin']['storage'], 'parts')
        self.assertEqual(len(by['Deliverables/a.bin']['parts']), 3)
        self.assertEqual(by['Deliverables/a.bin']['role'], 'deliverable')
        self.assertEqual(by['render.py']['role'], 'other')

    def test_identical_files_share_parts_and_restore(self):
        s = self.snap()
        self.assertEqual(len(list((s / 'parts').rglob('*.part'))), 3)  # deduplicated
        d = studio.restore(s, self.root / 'out')
        self.assertEqual((d / 'Deliverables/a.bin').read_bytes(), (self.src / 'Deliverables/b.bin').read_bytes())
        self.assertEqual((d / 'empty.txt').read_bytes(), b'')

    def test_missing_part_fails_closed(self):
        s = self.snap(); next((s / 'parts').rglob('*.part')).unlink()
        self.assertRaises((ValueError, FileNotFoundError), studio.verify, s)

    def test_reordered_parts_detected(self):
        s = self.snap(); m = studio.read(s / 'manifest.json')
        r = next(x for x in m['files'] if x['path'] == 'Deliverables/a.bin'); r['parts'].reverse()
        self._rewrite_manifest(s, m)
        self.assertRaises(ValueError, studio.verify, s)

    def test_payload_tamper_detected(self):
        s = self.snap(); (s / 'payload/render.py').write_text('print(666)')
        self.assertRaises(ValueError, studio.verify, s)

    def test_missing_commit_marker_fails(self):
        s = self.snap(); (s / 'COMMITTED.json').unlink()
        self.assertRaises(FileNotFoundError, studio.verify, s)

    def test_failed_snapshot_releases_lock_and_leaves_nothing(self):
        (self.src / 'HANDOFF.md').unlink()
        self.assertRaises(ValueError, self.snap)
        proj = self.repo / 'Projects/P'
        self.assertEqual(sorted(p.name for p in proj.iterdir()), [])  # no lock, no stage, no version

    def test_symlink_rejected(self):
        (self.src / 'link').symlink_to(self.src / 'README.md')
        self.assertRaises(ValueError, self.snap)

    def test_case_collision_rejected(self):
        (self.src / 'readme.md').write_text('dup')
        self.assertRaises(ValueError, self.snap)

    def test_restore_into_snapshot_rejected(self):
        s = self.snap(); self.assertRaises(FileExistsError, studio.restore, s, s / 'inner')

    def test_parent_from_other_project_rejected(self):
        studio.snapshot(self.repo, self.src, 'Q', 'v1', META, 10)
        # parent_version names a version only present under another project -> not found here
        self.assertRaises(FileNotFoundError, self.snap, 10, 'v2', {**META, 'parent_version': 'v9'})

    def test_catalogue_isolates_bad_snapshot(self):
        self.snap(); s2 = self.snap(version='v2', meta={**META, 'parent_version': 'v1'})
        (s2 / 'payload/README.md').write_text('tampered')
        c = studio.catalogue(self.repo)
        self.assertEqual([e['version'] for e in c['entries']], ['v1'])
        self.assertEqual(len(c['rejected']), 1)

    def test_extra_unlisted_file_rejected(self):
        """RC2 rejects unlisted payload files."""
        s = self.snap(); (s / 'payload/intruder.txt').write_text('x')
        self.assertRaises(ValueError, studio.verify, s)

    def test_rehashed_manifest_known_gap(self):
        """GAP (documented by author): commit marker is integrity, not authenticity. A consistent
        rewrite of payload+manifest+marker verifies."""
        s = self.snap(); (s / 'payload/render.py').write_text('print(2)')
        m = studio.read(s / 'manifest.json')
        r = next(x for x in m['files'] if x['path'] == 'render.py')
        r['bytes'] = 8; r['sha256'] = studio.digest(s / 'payload/render.py')
        self._rewrite_manifest(s, m)
        studio.verify(s)

    def test_parent_must_be_local_known_gap(self):
        """GAP: lineage requires the parent snapshot to be hydrated in the same local repository."""
        other = self.root / 'other-repo'
        studio.snapshot(other, self.src, 'P', 'v1', META, 10)
        self.assertRaises(FileNotFoundError, self.snap, 10, 'v2', {**META, 'parent_version': 'v1'})


if __name__ == '__main__':
    unittest.main()
