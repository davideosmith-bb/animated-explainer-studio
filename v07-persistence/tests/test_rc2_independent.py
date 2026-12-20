"""Independent host tests for Creative Studio v0.7 RC2 persistence (bundle/unbundle, receipts, inventory, cleanup).
Tests named *_gap assert CURRENT behaviour of a limitation; everything else asserts required behaviour."""
import io, json, os, shutil, sys, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'persistence'))
import studio  # noqa: E402

META = dict(title='t', harness='rc2', host='h', entrypoint='render.py', intent='i', status='draft', qa={})


class RC2Independent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.src = self.root / 'src'; self.src.mkdir(); self.repo = self.root / 'repo'
        for n in ('README.md', 'HANDOFF.md', 'render.py'): (self.src / n).write_text(n)
        (self.src / 'Deliverables').mkdir(); (self.src / 'Deliverables/film.bin').write_bytes(os.urandom(5000))

    def tearDown(self): self.tmp.cleanup()

    def snap(self, v='v1', meta=None, limit=1000, receipt=None):
        return studio.snapshot(self.repo, self.src, 'P', v, meta or META, limit, receipt)

    def bundle(self, limit=1500):
        return studio.bundle(self.snap(), self.root / 'bundle', limit)

    # --- transport integrity -------------------------------------------------
    def test_roundtrip_chunked_bundle_identical_tree(self):
        s = self.snap(); b = studio.bundle(s, self.root / 'b', 1500); d = studio.unbundle(b, self.root / 'r')
        files = lambda r: {p.relative_to(r).as_posix(): p.read_bytes() for p in r.rglob('*') if p.is_file()}
        self.assertEqual(files(s), files(d))

    def test_missing_part_rejected_no_output(self):
        b = self.bundle(); (b / '000002.part').unlink()
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r'); self.assertFalse((self.root / 'r').exists())

    def test_unexpected_transport_file_rejected(self):
        b = self.bundle(); (b / 'desktop.ini').write_text('x')
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r')

    def test_swapped_parts_rejected(self):
        b = self.bundle(); a, c = b / '000001.part', b / '000002.part'; t = a.read_bytes(); a.write_bytes(c.read_bytes()); c.write_bytes(t)
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r')

    def test_existing_destination_refused(self):
        b = self.bundle(); (self.root / 'r').mkdir(); self.assertRaises(FileExistsError, studio.unbundle, b, self.root / 'r')
        self.assertRaises(ValueError, studio.bundle, self.repo / 'Projects/P/v1', b, 0)

    def _rewrite_transport_with_zip(self, b, entries):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, 'w') as z:
            for name, data in entries: z.writestr(name, data)
        data = buf.getvalue()
        for p in b.glob('*.part'): p.unlink()
        (b / '000001.part').write_bytes(data)
        t = studio.read(b / 'TRANSPORT.json')
        t['parts'] = [{'path': '000001.part', 'bytes': len(data), 'sha256': studio.digest(b / '000001.part')}]
        t['bytes'] = len(data); t['sha256'] = t['parts'][0]['sha256']; studio.write(b / 'TRANSPORT.json', t)

    def test_zip_path_traversal_rejected(self):
        b = self.bundle(); self._rewrite_transport_with_zip(b, [('../escape.txt', 'x')])
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r'); self.assertFalse((self.root / 'escape.txt').exists())

    def test_zip_with_extra_file_rejected_by_inventory(self):
        s = self.snap(); b = studio.bundle(s, self.root / 'b', 0)
        entries = [(p.relative_to(s).as_posix(), p.read_bytes()) for p in s.rglob('*') if p.is_file()] + [('payload/intruder.txt', b'x')]
        self._rewrite_transport_with_zip(b, entries)
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r')

    def test_consistent_transport_rewrite_rejected_with_trusted_hash(self):
        """Final release: trusted expected hash rejects a self-consistent replacement."""
        s1 = self.snap(); (self.src / 'render.py').write_text('changed'); other = self.root / 'repo2'
        s2 = studio.snapshot(other, self.src, 'P', 'v1', META, 1000)
        b = studio.bundle(s2, self.root / 'b2', 1500)
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r', studio.digest(s1 / 'manifest.json'))
        self.assertFalse((self.root / 'r').exists())

    # --- inventory / unexpected files ----------------------------------------
    def test_extra_file_at_snapshot_root_rejected(self):
        s = self.snap(); (s / 'notes.txt').write_text('x'); self.assertRaises(ValueError, studio.verify, s)

    def test_hidden_os_file_rejected(self):
        s = self.snap(); (s / 'payload/.DS_Store').write_text('x'); self.assertRaises(ValueError, studio.verify, s)

    def test_catalogue_rejects_snapshot_with_extra_file(self):
        s = self.snap(); (s / 'payload/x').write_text('x'); c = studio.catalogue(self.repo)
        self.assertEqual(c['entries'], []); self.assertEqual(len(c['rejected']), 1)

    # --- receipts --------------------------------------------------------------
    def _receipt(self, s):
        r = self.root / 'receipt'; r.mkdir()
        for n in ('manifest.json', 'COMMITTED.json'): shutil.copy(s / n, r / n)
        return r

    def test_receipt_without_payload_in_new_repo(self):
        s = self.snap(); r = self._receipt(s); sha = studio.digest(s / 'manifest.json')
        d = studio.snapshot(self.root / 'repo3', self.src, 'P', 'v2', {**META, 'parent_version': 'v1', 'parent_manifest_sha256': sha}, 1000, r)
        m = studio.verify(d)['metadata']
        self.assertEqual((m['parent_verification'], m['parent_manifest_sha256']), ('manifest-only', sha))
        self.assertFalse((self.root / 'repo3/Projects/P/v1').exists())
        self.assertEqual(studio.catalogue(self.root / 'repo3')['entries'][0]['parent_verification'], 'manifest-only')

    def test_receipt_tampered_manifest_rejected(self):
        s = self.snap(); r = self._receipt(s); sha = studio.digest(s / 'manifest.json')
        m = studio.read(r / 'manifest.json'); m['metadata']['title'] = 'forged'; studio.write(r / 'manifest.json', m)
        self.assertRaises(ValueError, self.snap, 'v2', {**META, 'parent_version': 'v1', 'parent_manifest_sha256': sha}, 1000, r)

    def test_receipt_wrong_version_or_project_rejected(self):
        s = self.snap(); r = self._receipt(s); sha = studio.digest(s / 'manifest.json')
        self.assertRaises(ValueError, studio.snapshot, self.repo, self.src, 'Q', 'v2', {**META, 'parent_version': 'v1', 'parent_manifest_sha256': sha}, 1000, r)
        self.assertRaises(ValueError, self.snap, 'v3', {**META, 'parent_version': 'v0', 'parent_manifest_sha256': sha}, 1000, r)

    def test_receipt_requires_recorded_hash(self):
        s = self.snap(); r = self._receipt(s)
        self.assertRaises(ValueError, self.snap, 'v2', {**META, 'parent_version': 'v1'}, 1000, r)

    def test_self_parent_rejected(self):
        self.assertRaises(ValueError, self.snap, 'v1', {**META, 'parent_version': 'v1'})

    # --- cleanup ----------------------------------------------------------------
    def test_failed_snapshot_cleans_lock_and_stage(self):
        (self.src / 'HANDOFF.md').unlink(); self.assertRaises(ValueError, self.snap)
        self.assertEqual([p.name for p in (self.repo / 'Projects/P').iterdir()], [])

    def test_failed_unbundle_leaves_no_temp(self):
        b = self.bundle(); (b / '000001.part').write_bytes(b'bad'); before = set(self.root.iterdir())
        self.assertRaises(ValueError, studio.unbundle, b, self.root / 'r'); self.assertEqual(set(self.root.iterdir()), before)

    def test_failed_bundle_leaves_no_temp(self):
        s = self.snap(); (s / 'payload/x').write_text('x'); before = set(self.root.iterdir())
        self.assertRaises(ValueError, studio.bundle, s, self.root / 'b', 0); self.assertEqual(set(self.root.iterdir()), before)

    def test_mkdtemp_failure_releases_lock(self):
        with patch.object(studio.tempfile, 'mkdtemp', side_effect=OSError('disk full')): self.assertRaises(OSError, self.snap)
        self.assertFalse((self.repo / 'Projects/P/.write-lock').exists())

    def test_empty_project_dir_retained_gap(self):
        """By design (RC2 notes): project dir is retained after a failed first snapshot; catalogue ignores it."""
        (self.src / 'HANDOFF.md').unlink(); self.assertRaises(ValueError, self.snap)
        self.assertTrue((self.repo / 'Projects/P').is_dir()); self.assertEqual(studio.catalogue(self.repo)['rejected'], [])


if __name__ == '__main__':
    unittest.main()
