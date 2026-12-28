"""Offline decision aid. Does not authorise, execute, or verify remote claims."""
import json
import math
import re
import sys
from shutil import which


def inventory():
    # Presence only. No import, process launch or package search over network.
    return {k: ("present, untested" if which(k) else "not on PATH")
            for k in ("blender", "ffmpeg", "ffprobe", "node", "chromium",
                      "google-chrome", "magick", "inkscape", "espeak")}


def amount(n):
    return type(n) in (float, int) and 0 <= n < 1e15 and math.isfinite(n)


def prior_job(record):
    """Keep job evidence independent of current access. Never echo raw receipts."""
    if (record.get("failure", False) is False
            and record.get("prior_submission", False) is False
            and not any(k in record for k in ("job_id", "job_alias", "job_status", "charge_status"))):
        return None
    alias = record.get("job_alias")
    if not isinstance(alias, str) or not re.fullmatch(r"[A-Z]{1,6}-?[0-9]{1,8}", alias):
        alias = None
    status = record.get("job_status")
    charge = record.get("charge_status")
    return dict(job_alias=alias,
                job_status=status if status in ("pending", "failed", "cancelled", "completed") else "unknown",
                charge_status=charge if charge in ("pending", "charged", "not_charged", "refunded") else "unknown",
                warning="stop and reconcile job, output and charge before any new submission, no automatic retry")


def assess(task, option):
    """Keep the two-value interface, including the warning for direct callers."""
    state, reason = _route(task, option)
    job = prior_job(option)
    if job:
        if state in ("usable", "expenditure"):
            state = "unavailable"
        reason = job["warning"] + ". Current route: " + reason
    return state, reason


def _route(task, option):
    """Classify a single operation on one provider. Every field is advisory."""
    u = "unknown"
    if not option.get("id") or not task.get("operation"):
        raise ValueError("missing identity or operation")
    if option.get("available") is False:
        return "unavailable", "not exposed"
    if (option.get("available") is not True or not option.get("evidence")
            or not task.get("session") or option.get("session") != task["session"]):
        return u, "refresh evidence"
    if option.get("operation") != task["operation"] or option.get("fit") is False:
        return "unsuitable", "creative or format mismatch"
    if option.get("authenticated") is False:
        return "authorisation", "authenticate"
    if option.get("failure") is True:
        return "unavailable", "failure reported"
    if option.get("output") is False:
        return "unavailable", "output inaccessible"
    if not all(option.get(k) is True for k in ("fit","authenticated","output")):
        return u, "check suitability, access and retrieval"
    external = option.get("external")
    if external is True:
        if task.get("external") is False:
            return "unsuitable", "external processing declined"
    elif external is not False:
        return u, "check transfer boundary"
    cost = option.get("cost")
    if not amount(cost):
        return u, "request current cost"
    if cost > 0:
        if not option.get("unit") or not amount(option.get("balance")):
            return u, "verify balance and units"
        if option["balance"] < cost:
            return "unavailable", "insufficient funds"
        if task.get("spend") is False:
            return "unsuitable", "spending declined"
        return "expenditure", "check exact quote and independent permissions"
    if external:
        return "authorisation", "review processing and transfer scope"
    if option.get("tested") is not True:
        return u, "run local preflight"
    return "usable", "subject to fresh local validation and rights review"


def plan(record):
    rows = []
    seen = set()
    for opt in record["options"]:
        state, reason = assess(record["task"], opt)
        if opt["id"] in seen:
            raise ValueError("duplicate operation id")
        seen.add(opt["id"])
        row = dict(id=opt["id"], state=state, reason=reason)
        job = prior_job(opt)
        if job:
            row["prior_job"] = job
        rows.append(row)
    return dict(options=rows, local_candidates=[r["id"] for r in rows
                if r["state"]=="usable"], approved=False,
                fallback="Use agreed local treatment if verified, otherwise preserve original and hand off.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(inventory(), indent=2))
    else:
        with open(sys.argv[1], encoding="utf8") as stream:
            print(json.dumps(plan(json.load(stream)), indent=2))
