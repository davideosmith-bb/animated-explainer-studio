"""Offline decision aid. Does not authorise, execute, or verify remote claims."""
import json
import math
import sys
from shutil import which


def inventory():
    # Presence only. No import, process launch or package search over network.
    return {k: ("present, untested" if which(k) else "not on PATH")
            for k in ("blender", "ffmpeg", "ffprobe", "node", "chromium",
                      "google-chrome", "magick", "inkscape", "espeak")}


def amount(n):
    return type(n) in (float, int) and 0 <= n < 1e15 and math.isfinite(n)


def assess(task, option):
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
        return "unavailable", "stop and reconcile task, no automatic retry"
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
        rows.append(dict(id=opt["id"], state=state, reason=reason))
    return dict(options=rows, local_candidates=[r["id"] for r in rows
                if r["state"]=="usable"], approved=False,
                fallback="Use agreed local treatment if verified, otherwise preserve original and hand off.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps(inventory(), indent=2))
    else:
        with open(sys.argv[1], encoding="utf8") as stream:
            print(json.dumps(plan(json.load(stream)), indent=2))
