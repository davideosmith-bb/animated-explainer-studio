"""Adapted from Claude’s independent v0.8 RC1 adversarial probes for RC2.

Synthetic fixture decisions are not human approvals. Fixed findings now assert the required corrected behavior. Remaining explicit limitations are tested as such.

Run: REUSE_DIR=<skill>/v08-reuse python3 -m unittest -v test_v08_adversarial
Tests named test_SECURE_* assert that an attack or mistake is rejected.
Tests named test_FINDING_* assert a weakness that currently exists, so a
future fix turns them red deliberately. Each finding is listed in the report.
"""
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import reuse as r
studio = r.studio


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name); self.repo = self.root / 'repo'
        self.n = 0
        self.ledger = {'schema':'creative-studio.approvals/1','sequence':1,'decisions':[]}

    def stage(self, files=None):
        self.n += 1; d = self.root / f'src{self.n}'; d.mkdir()
        for k, v in (files or {'README.md': 'r', 'HANDOFF.md': 'h', 'engine.py': 'x=1'}).items():
            p = d / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(v)
        return d

    def meta(self, **kw):
        m = dict(category='engine', scope='shared', title='Cam', description='camera parallax', provenance='fixture',
                 rights='test-only', entrypoint='engine.py', host='test', harness='0.8.0-rc1', status='approved',
                 approved_by='EXPERIMENTAL FIXTURE', approval_evidence='fixture', tags=['camera'], dependencies=[])
        m.update(kw); return m

    def reg(self, rid='Cam', ver='v1', files=None, **kw):
        meta=self.meta(**kw); approve=meta['status']=='approved'
        if approve:
            r.check_meta(meta); meta['status']='tested'
        p=r.register(self.repo, self.stage(files), rid, ver, meta, ledger=self.ledger)
        if approve: self.decide(p)
        return p

    def decide(self,p,decision='approve'):
        self.ledger['decisions'].append(dict(pin=p,decision=decision,authorised_by='SYNTHETIC FIXTURE',evidence='test only'))

    def resolve(self,repo,p,scope):
        return r.resolve(repo,p,scope,ledger=self.ledger)

    def materialize(self,repo,p,scope,out):
        return r.materialize(repo,p,scope,out,ledger=self.ledger)

    def catalogue(self,repo,scope='shared'):
        return r.catalogue(repo,scope,ledger=self.ledger)


class Approval(Base):
    def test_SECURE_tested_not_materialized(self):
        p = self.reg(status='tested', approved_by=None, approval_evidence=None)
        self.assertRaises(ValueError, self.materialize, self.repo, p, 'P', self.root / 'o')
        self.assertFalse((self.root / 'o').exists())

    def test_SECURE_whitespace_approver_rejected(self):
        self.assertRaises(ValueError, self.reg, approved_by='   ')

    def test_FIXED_approval_not_self_asserted(self):
        self.assertRaises(ValueError,r.register,self.repo,self.stage(),'Cam','v1',self.meta(approved_by='model',approval_evidence='self assertion'))
        p=self.reg(status='tested'); self.assertRaises(ValueError,self.materialize,self.repo,p,'P',self.root/'o')
        self.decide(p); self.materialize(self.repo,p,'P',self.root/'o')

    def test_FIXED_tested_candidate_can_depend_on_tested_candidate(self):
        a = self.reg('Engine', status='tested', approved_by=None, approval_evidence=None)
        b=self.reg('Recipe2', status='tested', approved_by=None, approval_evidence=None, dependencies=[a]); r.resolve(self.repo,b,'P',evaluation=True)
        self.assertRaises(ValueError,self.resolve,self.repo,b,'P')

    def test_SECURE_forged_catalogue_cannot_materialize(self):
        p = self.reg(status='tested', approved_by=None, approval_evidence=None)
        cat = self.catalogue(self.repo); cat['entries'][0]['status'] = 'approved'
        self.assertEqual(len(r.search(cat, 'camera', 'P')), 1)  # search trusts the catalogue (documented)
        self.assertRaises(ValueError, self.materialize, self.repo, p, 'P', self.root / 'o')

    def test_FIXED_local_retag_does_not_authorise(self):
        # A writer who rewrites the snapshot consistently (manifest + COMMITTED) gets an "approved"
        # catalogue entry with a new hash; only an independently held pin detects it.
        p = self.reg(status='tested', approved_by=None, approval_evidence=None)
        loc = r.location(self.repo, p); m = json.loads((loc / 'manifest.json').read_text())
        m['metadata']['resource'].update(status='approved', approved_by='x', approval_evidence='y')
        studio.write(loc / 'manifest.json', m)
        c = json.loads((loc / 'COMMITTED.json').read_text())
        for k in list(c):
            if 'manifest' in k and 'sha' in k: c[k] = studio.digest(loc / 'manifest.json')
        studio.write(loc / 'COMMITTED.json', c)
        try:
            studio.verify(loc)
        except Exception:
            self.skipTest('COMMITTED format not reproducible by this probe')
        cat = self.catalogue(self.repo)
        self.assertEqual(cat['entries'][0]['status'], 'tested')
        self.assertRaises(ValueError, self.resolve, self.repo, p, 'P')  # original pin still protects

    def test_FIXED_revocation(self):
        p = self.reg(); self.reg(ver='v2'); self.decide(p,'revoke')
        self.assertRaises(ValueError,self.materialize,self.repo,p,'P',self.root/'o')
        self.assertEqual([e['status'] for e in self.catalogue(self.repo)['entries']], ['revoke', 'approved'])


class Pinning(Base):
    def test_SECURE_cross_version_hash(self):
        p1 = self.reg(); p2 = self.reg(ver='v2', files={'README.md': 'r', 'HANDOFF.md': 'h', 'engine.py': 'x=2'})
        self.assertRaises(ValueError, self.resolve, self.repo, dict(p1, manifest_sha256=p2['manifest_sha256']), 'P')

    def test_SECURE_traversal_ids(self):
        for bad in ('../x', 'a/b', '', '.hidden'):
            p = dict(category='engine', id=bad, version='v1', manifest_sha256='a' * 64)
            self.assertRaises(Exception, r.location, self.repo, p)

    def test_SECURE_category_swap(self):
        p = self.reg(); dst = self.repo / 'Library' / 'Cam' / 'v1'; dst.parent.mkdir(parents=True)
        shutil.copytree(r.location(self.repo, p), dst)
        self.assertRaises(ValueError, self.resolve, self.repo, dict(p, category='asset'), 'P')

    def test_SECURE_pin_upper_hex_rejected(self):
        p = self.reg(); self.assertRaises(ValueError, self.resolve, self.repo, dict(p, manifest_sha256=p['manifest_sha256'].upper()), 'P')

    def test_SECURE_dependency_stays_pinned_after_upgrade(self):
        d1 = self.reg('Dep'); c = self.reg('Con', dependencies=[d1]); self.reg('Dep', 'v2', files={'README.md': 'r', 'HANDOFF.md': 'h', 'engine.py': 'y'})
        _, m = self.resolve(self.repo, c, 'P'); self.assertEqual(m['metadata']['resource']['dependencies'][0]['version'], 'v1')

    def test_SECURE_engine_entrypoint_must_exist(self):
        self.assertRaisesRegex(ValueError, 'Entrypoint', self.reg, entrypoint='does_not_exist.py')

    def test_SECURE_readme_required(self):
        self.assertRaisesRegex(ValueError, 'README', self.reg, files={'engine.py': 'x'})


class Confidentiality(Base):
    def test_SECURE_private_dep_of_other_client(self):
        a = self.reg('A', scope='ClientA')
        self.assertRaises(ValueError, self.reg, 'B', scope='ClientB', dependencies=[a])

    def test_SECURE_shared_brand_cannot_reference_private(self):
        a = self.reg('Logo', scope='ClientA', category='asset')
        brand = {'identity': {}, 'usage_rules': ['x'], 'roles': {'logo': a}}
        files = {'README.md': 'r', 'HANDOFF.md': 'h', 'brand.json': json.dumps(brand)}
        self.assertRaises(ValueError, self.reg, 'Br', category='brand', entrypoint='brand.json', files=files, dependencies=[a])

    def test_SECURE_search_excludes_other_scope(self):
        self.reg('A', scope='ClientA', description='secret merger campaign')
        self.assertEqual(r.search(self.catalogue(self.repo), 'merger', 'ClientB'), [])

    def test_FIXED_shared_catalogue_hides_private_scopes(self):
        self.reg('A', scope='ClientA', description='secret merger campaign')
        self.assertNotIn('secret merger', json.dumps(self.catalogue(self.repo))); self.assertIn('secret merger',json.dumps(self.catalogue(self.repo,'ClientA')))

    def test_LIMITATION_scope_is_case_sensitive(self):
        a = self.reg('A', scope='ClientA')
        self.assertRaises(ValueError, self.resolve, self.repo, a, 'clienta')  # safe direction, but brittle identity

    def test_SECURE_project_named_shared_sees_no_private(self):
        a = self.reg('A', scope='ClientA'); self.assertRaises(ValueError, self.resolve, self.repo, a, 'shared')


class Dependencies(Base):
    def test_SECURE_deep_chain_corruption(self):
        a = self.reg('A'); b = self.reg('B', dependencies=[a]); c = self.reg('C', dependencies=[b])
        (r.location(self.repo, a) / 'payload' / 'engine.py').write_text('tampered')
        self.assertRaises(ValueError, self.materialize, self.repo, c, 'P', self.root / 'o')
        self.assertFalse((self.root / 'o').exists())

    def test_SECURE_missing_dependency(self):
        a = self.reg('A'); b = self.reg('B', dependencies=[a])
        shutil.rmtree(self.repo / 'Engines' / 'A')
        self.assertRaises(Exception, self.resolve, self.repo, b, 'P')

    def test_FIXED_diamond_memoized(self):
        prev = [self.reg('L0')]
        for i in range(1, 7):
            prev = [self.reg(f'L{i}a', dependencies=prev), self.reg(f'L{i}b', dependencies=prev)]
        top = self.reg('Top', dependencies=prev)
        calls = []; orig = studio.verify
        with mock.patch.object(studio, 'verify', side_effect=lambda p: calls.append(p) or orig(p)):
            self.resolve(self.repo, top, 'P')
        self.assertEqual(len(calls), 14)  # every unique node verified once for this graph
        self.distinct = len(set(map(str, calls)))
        self.assertEqual(self.distinct, 14)

    def test_LIMITATION_materialize_restores_selected_only(self):
        a = self.reg('A'); b = self.reg('B', dependencies=[a], files={'README.md': 'r', 'HANDOFF.md': 'h', 'engine.py': 'b'})
        out = self.materialize(self.repo, b, 'P', self.root / 'o')
        self.assertEqual(sorted(p.name for p in Path(out).rglob('*') if p.is_file()), ['HANDOFF.md', 'README.md', 'engine.py'])


class Cache(Base):
    def contract(self, **kw):
        c = dict(task='t', scope='P', environment={'python': '3.13'}, parameters={'w': 1}, dependency_boundary='whole', deterministic=True)
        c.update(kw); return c

    def put(self):
        inp = self.stage({'a.py': 'print(1)'}); key = r.task_key(inp, self.contract())
        out = self.root / 'outv'; out.mkdir(); (out / 'f.mp4').write_bytes(b'video')
        r.cache_put(self.root / 'cache', key, out, 1.0); return inp, key

    def test_SECURE_bitflip(self):
        _, k = self.put(); (self.root / 'cache' / k / 'outputs' / 'f.mp4').write_bytes(b'vidxo')
        self.assertRaises(ValueError, r.cache_get, self.root / 'cache', k, self.root / 'r'); self.assertFalse((self.root / 'r').exists())

    def test_SECURE_extra_file(self):
        _, k = self.put(); (self.root / 'cache' / k / 'outputs' / '.DS_Store').write_text('x')
        self.assertRaises(ValueError, r.cache_get, self.root / 'cache', k, self.root / 'r')

    def test_SECURE_receipt_key_swap(self):
        _, k = self.put(); rc = self.root / 'cache' / k / 'receipt.json'; m = json.loads(rc.read_text()); m['key'] = 'b' * 64; rc.write_text(json.dumps(m))
        self.assertRaises(ValueError, r.cache_get, self.root / 'cache', k, self.root / 'r')

    def test_LIMITATION_consistent_receipt_rewrite_accepted(self):
        _, k = self.put(); e = self.root / 'cache' / k
        (e / 'outputs' / 'f.mp4').write_bytes(b'evil!'); m = json.loads((e / 'receipt.json').read_text())
        m['outputs'] = r.inventory(e / 'outputs'); (e / 'receipt.json').write_text(json.dumps(m))
        self.assertTrue(r.cache_get(self.root / 'cache', k, self.root / 'r')['hit'])

    def test_SECURE_key_traversal(self):
        self.assertRaises(ValueError, r.cache_get, self.root / 'cache', '../x', self.root / 'r')

    def test_SECURE_rename_input_invalidates(self):
        inp, k = self.put(); (inp / 'a.py').rename(inp / 'b.py'); self.assertNotEqual(k, r.task_key(inp, self.contract()))

    def test_SECURE_contract_key_order_stable(self):
        inp = self.stage({'a': '1'}); c = self.contract(); c2 = dict(reversed(list(c.items())))
        self.assertEqual(r.task_key(inp, c), r.task_key(inp, c2))

    def test_SECURE_string_deterministic_rejected(self):
        inp = self.stage({'a': '1'}); self.assertRaises(ValueError, r.task_key, inp, self.contract(deterministic='true'))

    def test_SECURE_symlink_input(self):
        inp = self.stage({'a': '1'}); (inp / 'l').symlink_to('/etc/hostname'); self.assertRaises(ValueError, r.task_key, inp, self.contract())

    def test_SECURE_symlinked_dir_input(self):
        inp = self.stage({'a': '1'}); other = self.stage({'secret': 's'}); (inp / 'd').symlink_to(other, target_is_directory=True)
        self.assertRaises(ValueError, r.task_key, inp, self.contract())

    def test_FIXED_environment_captured(self):
        # Contract environment is caller-declared; a real runtime change with an unchanged
        # contract produces the same key and a stale hit.
        inp, k = self.put()
        with mock.patch.object(sys, 'version', 'different runtime'):
            self.assertNotEqual(k, r.task_key(inp, self.contract()))

    def test_LIMITATION_stale_lock_blocks_forever(self):
        inp = self.stage({'a': '1'}); k = r.task_key(inp, self.contract())
        (self.root / 'cache').mkdir(); (self.root / 'cache' / (k + '.lock')).mkdir()
        out = self.root / 'o2'; out.mkdir(); (out / 'f').write_text('x')
        self.assertRaises(FileExistsError, r.cache_put, self.root / 'cache', k, out, 1)

    def test_SECURE_put_same_key_twice(self):
        _, k = self.put(); out = self.root / 'o3'; out.mkdir(); (out / 'f').write_text('y')
        self.assertRaises(FileExistsError, r.cache_put, self.root / 'cache', k, out, 1)

    def test_SECURE_restore_into_cache_rejected(self):
        _, k = self.put(); self.assertRaises(FileExistsError, r.cache_get, self.root / 'cache', k, self.root / 'cache' / 'x')

    def test_FIXED_telemetry_rejects_bool_and_unknown_keys(self):
        log=self.root/'ev.jsonl'
        self.assertRaises(ValueError,r.telemetry,log,{'action':'render','elapsed_s':True})
        self.assertRaises(ValueError,r.telemetry,log,{'action':'render','invented':1})

    def test_SECURE_telemetry_nan(self):
        self.assertRaises(ValueError, r.telemetry, self.root / 'e', {'action': 'render', 'elapsed_s': float('nan')})


class Plans(Base):
    def test_FIXED_plan_requires_verified_pins(self):
        ghost = dict(category='engine', id='Ghost', version='v9', manifest_sha256='c' * 64)
        self.assertRaises((ValueError,OSError),r.derivative_plan,dict(project_id='P', version='v1', manifest_sha256='a' * 64), [{'id': 'portrait'}], 'x', [ghost], 'P',repo=self.repo,ledger=self.ledger)

    def test_SECURE_plan_requires_intent(self):
        self.assertRaises(ValueError, r.derivative_plan, dict(project_id='P', version='v1', manifest_sha256='a' * 64), [{'id': 'p'}], '  ', [], 'P')


if __name__ == '__main__':
    unittest.main()
