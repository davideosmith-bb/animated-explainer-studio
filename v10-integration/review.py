"""Optional local checks for host discovery and bounded external proposals.

Advice only. No provider API, authorisation, transfers, secrets or generation.
"""
from datetime import datetime, timezone
import json
import re
import sys
import tempfile
from pathlib import Path
from options import amount, inventory, plan, prior_job

PIN = re.compile(r"[0-9a-f]{64}")
FIELDS = ("session", "provider", "account_alias", "model", "operation",
          "purpose", "settings_sha256", "source_sha256", "unit")


def present(value):
    return isinstance(value, str) and value.strip() == value and bool(value)


def review(request, limits, now):
    """Compare two independently collected records. Never grant permission."""
    issues = []
    for key in FIELDS:
        if not present(request.get(key)) or request[key] != limits.get(key):
            issues.append("missing or changed " + key)
        elif key.endswith("_sha256") and not PIN.fullmatch(request[key]):
            issues.append("invalid " + key)
    for key in ("transfer", "processing", "spend"):
        if limits.get(key) is not True:
            issues.append("no scoped permission for " + key)
    for key in ("rights_checked", "terms_checked", "output_supported",
                "quote_confirmed", "authenticated"):
        if request.get(key) is not True:
            issues.append("verify " + key)
    for key, row in (("quote_expiry", request), ("decision_expiry", limits)):
        try:
            if datetime.fromisoformat(row[key]) <= now:
                issues.append("expired " + key)
        except (ValueError, KeyError, TypeError):
            issues.append("invalid " + key)
    cost = request.get("cost")
    for key, row in (("balance", request), ("ceiling", limits)):
        if not amount(cost) or not amount(row.get(key)) or cost > row[key]:
            issues.append("check cost against " + key)
    job = prior_job(request)
    if request.get("prior_submission") is not False or job:
        issues.append("reconcile previous or unknown job state")
    result = dict(approved=False, issues=issues,
                  next="hold" if issues else "independent owner-scope and host check")
    if job:
        result["prior_job"] = job
    return result


def discover(workspace):
    from integration import preflight
    return dict(hints=inventory(), evidence=preflight(workspace),
                remote="unknown until reviewed by host", approved=False)


def match(record):
    """Reprobe claimed v10 local routes. Do not promote external declarations."""
    result = plan(record)
    local = result.pop("local_candidates")
    result["proposed_local"] = local
    result["local_probe_matches"] = []
    if local:
        from integration import LOCAL_CAPS
        with tempfile.TemporaryDirectory() as workspace:
            proof = discover(workspace)["evidence"]
        result["evidence"] = proof
        for option, row in zip(record["options"], result["options"]):
            if option["id"] not in local:
                continue
            caps = option.get("requires")
            states = [proof["checks"].get(k, {}).get("state")
                      if isinstance(k, str) and k in LOCAL_CAPS else None
                      for k in caps] if isinstance(caps, list) else []
            if "failed" in states:
                row.update(state="unavailable", reason="required local probe failed")
            elif not states or any(state != "verified" for state in states):
                row.update(state="unknown", reason="required local capability not verified")
            else:
                result["local_probe_matches"].append(option["id"])
                row["reason"] = "required local probes passed, check representative output and rights"
    result["scope"] = "Probe matches establish local building blocks only. Inspect representative output."
    return result


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--discover", type=Path, metavar="WORKSPACE")
    group.add_argument("--match", type=Path, metavar="OPTIONS")
    group.add_argument("--review", nargs=2, type=Path, metavar=("REQUEST", "LIMITS"))
    a = p.parse_args()
    def read(path):
        return json.loads(path.read_text(encoding="utf-8"))
    if a.discover:
        data = discover(a.discover)
    elif a.match:
        data = match(read(a.match))
    else:
        data = review(read(a.review[0]), read(a.review[1]), datetime.now(timezone.utc))
    print(json.dumps(data, indent=2))
    if data.get("issues"):
        sys.exit(2)
