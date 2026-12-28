"""Simulations only. Provider calls and credentials are absent."""
import unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from options import plan

task = dict(session="fixture", operation="still-to-shot")
local = dict(id="local", operation=task["operation"], session="fixture",
             available=True, evidence="simulated", authenticated=True, fit=True,
             external=False, output=True, tested=True, cost=0)
cloud = dict(local, id="a", external=True, unit="credits", cost=25, balance=25)

def run(*providers, **changes):
    result = plan(dict(task=dict(task, **changes), options=providers))
    assert result["approved"] is False
    return [x["state"] for x in result["options"]]

class Routing(unittest.TestCase):
    def test_empty(self): self.assertEqual(run(), [])
    def test_local(self): self.assertEqual(run(local), ["usable"])
    def test_multiple(self): self.assertEqual(run(cloud,dict(cloud,id="b")), ["expenditure"]*2)
    def test_auth(self): self.assertEqual(run(dict(cloud,authenticated=False)), ["authorisation"])
    def test_free_external(self): self.assertEqual(run(dict(cloud,cost=0)), ["authorisation"])
    def test_balance(self): self.assertEqual(run(dict(cloud,balance=None)), ["unknown"])
    def test_insufficient(self): self.assertEqual(run(dict(cloud,balance=24)), ["unavailable"])
    def test_declined(self): self.assertEqual(run(cloud,local,external=False), ["unsuitable","usable"])
    def test_failure(self): self.assertEqual(run(dict(cloud,failure=True),local), ["unavailable","usable"])
    def test_missing_output(self): self.assertEqual(run(dict(cloud,output=False)), ["unavailable"])
    def test_host_change(self): self.assertEqual(run(local,session="other"), ["unknown"])
    def test_bad_cost(self):
        for bad in (-1,None,False,float("nan"),float("inf"),"0"):
            self.assertEqual(run(dict(cloud,cost=bad)), ["unknown"])
    def test_duplicate(self): self.assertRaises(ValueError,run,local,local)
    def test_wrong_task(self): self.assertEqual(run(cloud,operation="speech"), ["unsuitable"])
    def test_unprobed(self): self.assertEqual(run(dict(local,tested=False)), ["unknown"])
    def test_no_spend(self): self.assertEqual(run(cloud,spend=False), ["unsuitable"])
    def test_no_evidence(self): self.assertEqual(run(dict(local,evidence="")), ["unknown"])
    def test_unavailable(self): self.assertEqual(run(dict(local,available=False)), ["unavailable"])


class Reconciliation(unittest.TestCase):
    def test_warning_survives_access_matrix(self):
        from itertools import product
        from options import assess
        for visible, fresh, fit, auth in product([False, True], repeat=4):
            with self.subTest(visible=visible, fresh=fresh, fit=fit, auth=auth):
                opt = dict(cloud, available=visible, session="fixture" if fresh else "old",
                           fit=fit, authenticated=auth, failure=True)
                state, reason = assess(task, opt)
                self.assertIn("reconcile", reason)
                self.assertNotIn(state, ("usable", "expenditure"))
                result = plan(dict(task=task, options=[opt, local]))
                self.assertFalse(result["approved"])
                self.assertEqual(result["local_candidates"], ["local"])
                failed, clean = result["options"]
                self.assertNotIn("prior_job", clean)
                self.assertEqual(failed["prior_job"]["charge_status"], "unknown")
                self.assertEqual(failed["prior_job"]["job_status"], "unknown")
                self.assertIn("no automatic retry", failed["prior_job"]["warning"])

    def test_reconnection_does_not_clear_evidence(self):
        opt = dict(cloud, job_alias="D-085", job_status="failed", charge_status="pending")
        for auth in (False, True):
            row = plan(dict(task=task, options=[dict(opt, authenticated=auth)]))["options"][0]
            self.assertEqual(row["prior_job"]["job_alias"], "D-085")
            self.assertEqual(row["prior_job"]["job_status"], "failed")
            self.assertEqual(row["prior_job"]["charge_status"], "pending")
            self.assertNotEqual(row["state"], "expenditure")
        self.assertIn("authenticate", plan(dict(task=task, options=[
            dict(opt, authenticated=False)]))["options"][0]["reason"])

    def test_unknown_prior_submission(self):
        for status in (True, None, 0, "unknown"):
            self.assertEqual(run(dict(cloud, prior_submission=status)), ["unavailable"])

    def test_never_echo_raw_job_evidence(self):
        opt = dict(cloud, job_id="private-value", job_alias="private-value",
                   job_status=["private-value"], charge_status={"private-value": 1})
        result = plan(dict(task=task, options=[opt]))
        self.assertNotIn("private-value", str(result))
        job = result["options"][0]["prior_job"]
        self.assertIsNone(job["job_alias"])
        self.assertEqual(job["charge_status"], "unknown")
        self.assertEqual(job["job_status"], "unknown")
