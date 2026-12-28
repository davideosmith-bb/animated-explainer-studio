"""Offline synthetic records. No customer data or remote actions."""
import sys
from pathlib import Path
from datetime import datetime, timezone
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from review import review, match, FIELDS

now = datetime(2026, 1, 1, tzinfo=timezone.utc)
future = "2026-01-02T00:00:00+00:00"
common = {k: ("a"*64 if k.endswith("_sha256") else "fixture") for k in FIELDS}
proposal = dict(common, quote_expiry=future, cost=12, balance=12, prior_submission=False,
                rights_checked=True, terms_checked=True, authenticated=True,
                output_supported=True, quote_confirmed=True)
limits = dict(common, decision_expiry=future, ceiling=12, transfer=True, processing=True, spend=True)
opt = dict(id="local",operation="draw",session="fixture",evidence="simulated",
           available=True,authenticated=True,fit=True,external=False,output=True,
           tested=True,cost=0,requires=["procedural-video","raster-graphics"])


class Review(unittest.TestCase):
    def blocked(self, a=proposal, b=limits):
        result=review(a,b,now)
        self.assertEqual(result["next"], "hold")
        self.assertFalse(result["approved"])
        self.assertTrue(result["issues"])

    def test_match_still_requires_review(self):
        data=review(proposal,limits,now)
        self.assertFalse(data["approved"])
        self.assertFalse(data["issues"])

    def test_scope(self):
        for k in FIELDS:
            self.blocked(dict(proposal,**{k:"other"}))

    def test_invalid_pin(self):
        self.blocked(dict(proposal,source_sha256="x"),dict(limits,source_sha256="x"))

    def test_transfer_only(self):
        self.blocked(b=dict(limits,spend=False))

    def test_refusals(self):
        for k in ("transfer","processing","spend"):
            for false in (False,None,1,"yes"):
                self.blocked(b=dict(limits,**{k:false}))

    def test_balance(self): self.blocked(dict(proposal,balance=11))
    def test_increased_cost(self): self.blocked(dict(proposal,cost=13,balance=100))
    def test_unknown_quote(self): self.blocked(dict(proposal,quote_confirmed=None))
    def test_expired_quote(self): self.blocked(dict(proposal,quote_expiry=now.isoformat()))
    def test_expired_limit(self): self.blocked(b=dict(limits,decision_expiry=now.isoformat()))
    def test_naive_time(self): self.blocked(dict(proposal,quote_expiry="2026-09-09"))
    def test_pending_job(self):
        for state in (True,None,0):
            self.blocked(dict(proposal,prior_submission=state))

    def test_uncertain_evidence(self):
        for k in ("terms_checked","rights_checked","authenticated","output_supported"):
            self.blocked(dict(proposal,**{k:False}))

    def test_invalid_cost(self):
        for c in (-1,True,None,"0",float("inf")):
            self.blocked(dict(proposal,cost=c))

    def simulated(self, caps, change):
        record=dict(task=dict(session="fixture",operation="draw"),options=[dict(opt,**change)])
        with patch("review.discover",return_value=dict(evidence=dict(checks=caps))):
            return match(record)["local_probe_matches"]

    def test_reprobe(self):
        caps={k:dict(state="verified") for k in opt["requires"]}
        self.assertEqual(self.simulated(caps,{}),["local"])
        caps["procedural-video"]["state"]="failed"
        self.assertEqual(self.simulated(caps,{}),[])

    def test_native_claim_unverified(self):
        self.assertEqual(self.simulated({},dict(requires=["native-video"])),[])

    def test_no_required_evidence(self):
        self.assertEqual(self.simulated({},dict(requires=[])),[])

    def test_external_cannot_inherit(self):
        self.assertEqual(self.simulated({},dict(external=True)),[])

class EffectiveLocalState(unittest.TestCase):
    def check_state(self, state, requires, checks):
        record=dict(task=dict(session='fixture',operation='draw'),
                    options=[dict(opt,requires=requires)])
        with patch('review.discover',return_value=dict(evidence=dict(checks=checks))):
            data=match(record)
        self.assertEqual(data['options'][0]['state'],state)
        self.assertEqual(data['local_probe_matches'], ['local'] if state=='usable' else [])
        self.assertFalse(data['approved'])

    def test_tool_missing(self):
        self.check_state('unavailable', opt['requires'],
          {'raster-graphics':dict(state='verified'),'procedural-video':dict(state='failed')})

    def test_incomplete(self):
        self.check_state('unknown',opt['requires'],{'procedural-video':dict(state='verified')})

    def test_unsupported(self):
        self.check_state('unknown',['native-video'],{'native-video':dict(state='verified')})

    def test_unverified(self):
        self.check_state('unknown',['local-files'],{'local-files':dict(state='unverified')})

    def test_malformed(self):
        for caps in (None,[],[{}],'local-files'):
            self.check_state('unknown',caps,{})

    def test_mixed_failure(self):
        self.check_state('unavailable',['native-video','procedural-video'],
                          {'procedural-video':dict(state='failed')})

    def test_verified(self):
        self.check_state('usable',opt['requires'],{k:dict(state='verified') for k in opt['requires']})


class JobHold(unittest.TestCase):
    def test_prior_job_overrides_fresh_claim(self):
        for changes in (dict(failure=True), dict(job_alias="K19", job_status="failed"),
                        dict(charge_status="unknown")):
            result = review(dict(proposal, **changes), limits, now)
            self.assertEqual(result["next"], "hold")
            self.assertFalse(result["approved"])
            self.assertIn("no automatic retry", result["prior_job"]["warning"])

    def test_match_keeps_job_during_local_reprobe(self):
        remote = dict(opt, id="remote", external=True, authenticated=False,
                      failure=True, job_alias="K19")
        caps = {k:dict(state="verified") for k in opt["requires"]}
        with patch("review.discover", return_value=dict(evidence=dict(checks=caps))):
            result = match(dict(task=dict(session="fixture", operation="draw"),
                                options=[remote, opt]))
        self.assertFalse(result["approved"])
        self.assertEqual(result["local_probe_matches"], ["local"])
        self.assertEqual(result["options"][0]["prior_job"]["job_alias"], "K19")
