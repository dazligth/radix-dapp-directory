"""Weekly scan: check every entry in list.json against the inclusion criteria.

Checks the automatable parts of CRITERIA.md:
  §2.1 valid dApp definition with name, description and icon_url
  §2.2 at least one claimed website verified both ways (radix.json + claimed_websites)
  §2.3 icon_url loads through the wallet's image service
  §2.4 list entry is valid (tools/validate_list.py)
  §3   a component verified both ways with a user transaction in the last 12 months
       (the dApp definition claims it and its dapp_definition metadata points back;
       none: fails; tools need an exception, §7)
It also counts the user transactions of the last 30 days that touch the dApp's claimed
components (a usage figure for the dashboard; not a criterion).
Scope (services and platforms, no pure collections or tokens) needs a human and is
not checked here.

It also compares against the latest pin (newest tag vYYYY.MM.DD):
  - list.json now versus list.json at the pin
  - live on-ledger metadata, icon bytes and website verification versus the
    pin's snapshot (snapshots/<pin>/manifest.json)

Usage: python tools/scan.py list.json scan.json scan-report.md
Writes the results as JSON and a Markdown report. Exit code is always 0 unless the
scan itself crashes; the number of failing entries is printed on the last line.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit as A  # noqa: E402
import icon_check as I  # noqa: E402
import validate_list as V  # noqa: E402
import pin as P  # noqa: E402
import snapshot as SN  # noqa: E402
import subprocess  # noqa: E402

MAX_COMPONENTS = 25
ACTIVE_DAYS = 365
USE_DAYS = 30
USE_CAP = 1000  # stop counting there; the dashboard shows "1000+"
USE_MAX_COMPONENTS = 100  # large DEXs claim many pools; counting stops at USE_CAP anyway


def retry(fn, *args, ok=lambda r: r, tries=2):
    result = None
    for _ in range(tries):
        try:
            result = fn(*args)
        except Exception as ex:  # network errors count as a failed attempt
            result = ex
        if not isinstance(result, Exception) and ok(result):
            return result
    return result


def points_back(component, dapp_def):
    """True if the component's own metadata names the dApp definition (two-way verification)."""
    md = A.metadata(component)
    refs = md.get("dapp_definition"), md.get("dapp_definitions")
    return any(r == dapp_def or (isinstance(r, list) and dapp_def in r) for r in refs)


def usage(comps, since):
    """Distinct user transactions since `since` touching any of the components. Returns (count, capped)."""
    seen = set()
    for c in comps[:USE_MAX_COMPONENTS]:
        cursor = None
        while True:
            body = {"affected_global_entities_filter": [c], "order": "Desc", "limit_per_page": 100, "kind_filter": "User"}
            if cursor:
                body["cursor"] = cursor
            r = A.gw("/stream/transactions", body)
            older = False
            for t in r["items"]:
                if (t.get("confirmed_at") or "") < since:
                    older = True
                    break
                seen.add(t.get("intent_hash") or t.get("state_version"))
                if len(seen) >= USE_CAP:
                    return len(seen), True
            cursor = r.get("next_cursor")
            if older or not cursor:
                break
    return len(seen), False


def scan_entry(entry, cutoff, use_since=None):
    addr = entry["address"]
    out = {"name": entry["name"], "address": addr, "group": entry["category"], "failures": [], "rules": []}

    def fail(msg, rule):
        out["failures"].append(msg)
        out["rules"].append(rule)
    md = retry(A.metadata, addr)
    if isinstance(md, Exception) or md is None:
        fail(f"metadata could not be read: {md}", "metadata")
        return out
    if md.get("account_type") != "dapp definition":
        fail("account_type is not 'dapp definition'", "metadata")
    for key in ("name", "description", "icon_url"):
        if not (md.get(key) or "").strip():
            fail(f"metadata has no {key}", "metadata")
    out["md_name"] = md.get("name")

    sites = []
    for origin in md.get("claimed_websites") or []:
        s = retry(A.check_site, origin, addr, ok=lambda r: r.get("well_known_lists_dapp"))
        if isinstance(s, Exception):
            s = {"origin": origin, "error": str(s), "well_known_lists_dapp": False}
        sites.append({"origin": origin, "status": s.get("status") or s.get("error"),
                      "verified": bool(s.get("well_known_lists_dapp"))})
    out["sites"] = sites
    if not any(s["verified"] for s in sites):
        fail("no claimed website is verified both ways", "website")

    icon = md.get("icon_url")
    if icon:
        res = retry(I.check, icon, ok=lambda r: r[0])
        ok, status = res if isinstance(res, tuple) else (False, str(res))
        out["icon"] = status
        if not ok:
            fail(f"icon_url does not load through the wallet's image service ({status})", "icon")

    claimed = [e for e in (md.get("claimed_entities") or []) if e.startswith("component_")]
    comps = [c for c in claimed[:USE_MAX_COMPONENTS]
             if retry(points_back, c, addr, ok=lambda r: True) is True]
    out["components_claimed"] = len(claimed)
    out["components"] = len(comps)  # verified both ways; only these count (CRITERIA.md §3)
    if not comps:
        fail("no component verified both ways (claimed by the dApp definition and pointing back), "
             f"so it shows no on-ledger activity ({len(claimed)} claimed)", "activity")
    if comps:
        last = None
        for c in comps[:MAX_COMPONENTS]:
            lt = retry(A.last_tx, c, ok=lambda r: True)
            if isinstance(lt, str) and (last is None or lt > last):
                last = lt
        out["component_last_tx"] = last
        if last is None or last < cutoff:
            fail(f"no component transaction in the last 12 months (last: {(last or 'none')[:10]})", "activity")
        if use_since and last and last >= use_since:
            try:
                out["use_30d"], out["use_capped"] = usage(comps, use_since)
            except Exception:
                out["use_30d"] = None
        elif use_since:
            out["use_30d"], out["use_capped"] = 0, False
    return out


RULES = {"metadata", "website", "icon", "activity"}


def load_exceptions(path="exceptions.json"):
    """Exceptions decided by the maintainers (CRITERIA.md §7). Returns ({(address, rule): exc}, errors)."""
    if not os.path.exists(path):
        return {}, []
    with open(path, encoding="utf-8") as f:
        items = json.load(f).get("exceptions", [])
    table, errors = {}, []
    for i, x in enumerate(items):
        missing = [k for k in ("address", "name", "rule", "reason", "decided") if not x.get(k)]
        if missing or x.get("rule") not in RULES:
            errors.append(f"exceptions.json entry {i}: missing {missing} or unknown rule {x.get('rule')!r}")
            continue
        table[(x["address"], x["rule"])] = x
    return table, errors


def check_highlights(doc, path="highlights.json"):
    """Every highlighted entry needs a recorded reason (CRITERIA.md §4, §8). Returns ({address: reason}, errors)."""
    if not os.path.exists(path):
        return {}, [f"{path} is missing"]
    with open(path, encoding="utf-8") as f:
        items = json.load(f).get("highlights", [])
    reasons, errors = {}, []
    for i, x in enumerate(items):
        missing = [k for k in ("address", "name", "reason", "recorded") if not x.get(k)]
        if missing:
            errors.append(f"{path} entry {i}: missing {missing}")
            continue
        reasons[x["address"]] = x["reason"]
    for e in doc.get("highlighted", []):
        if e["address"] not in reasons:
            errors.append(f"highlighted entry {e['name']} has no reason in {path}")
    return reasons, errors


def load_notices(path="notices.json"):
    """Risk notices per dApp: special risks with evidence (CRITERIA.md §9). Returns ({address: notice}, errors)."""
    if not os.path.exists(path):
        return {}, []
    with open(path, encoding="utf-8") as f:
        items = json.load(f).get("notices", [])
    notices, errors = {}, []
    for i, x in enumerate(items):
        missing = [k for k in ("address", "name", "notice", "source", "recorded") if not x.get(k)]
        if missing:
            errors.append(f"{path} entry {i}: missing {missing}")
            continue
        notices[x["address"]] = x
    return notices, errors


def apply_exceptions(result, table):
    """Moves failures covered by an exception to result['excepted'].

    Exceptions do not expire (CRITERIA.md §7). If the entry also fails another rule, the
    exception is flagged for withdrawal in result['reconsider']."""
    keep, keep_rules, result["excepted"], result["excepted_rules"] = [], [], [], []
    for msg, rule in zip(result["failures"], result["rules"]):
        exc = table.get((result["address"], rule))
        if exc:
            result["excepted"].append(f"{msg} (exception decided {exc['decided']}: {exc['reason']})")
            result["excepted_rules"].append(rule)
        else:
            keep.append(msg)
            keep_rules.append(rule)
    result["failures"], result["rules"] = keep, keep_rules
    result["reconsider"] = bool(result["excepted"] and keep)


def short(v, n=80):
    t = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return t if len(t) <= n else t[: n - 1] + "…"


def list_diff(pinned, current):
    """Entries added, removed or changed in list.json since the pin."""
    def index(doc):
        return {e["address"]: e for g in V.GROUPS for e in doc.get(g, [])}
    old, new = index(pinned), index(current)
    changes = []
    for a in new.keys() - old.keys():
        changes.append(f"added: {new[a]['name']} ({new[a]['category']}) `{a}`")
    for a in old.keys() - new.keys():
        changes.append(f"removed: {old[a]['name']} ({old[a]['category']}) `{a}`")
    for a in new.keys() & old.keys():
        for k in ("name", "category", "dAppCategory", "tags"):
            if old[a].get(k) != new[a].get(k):
                changes.append(f"changed {k} of {new[a]['name']}: {short(old[a].get(k))} → {short(new[a].get(k))}")
    return sorted(changes)


def drift(pinned, live):
    """Differences between the pin's snapshot of one entry and its live state."""
    out = []
    om, nm = pinned.get("metadata", {}), live.get("metadata", {})
    for k in sorted(om.keys() | nm.keys()):
        if om.get(k) != nm.get(k):
            out.append(f"metadata `{k}`: {short(om.get(k))} → {short(nm.get(k))}")
    oi, ni = pinned.get("icon_origin", {}), live.get("icon_origin", {})
    if oi.get("sha256") and ni.get("sha256") and oi["sha256"] != ni["sha256"]:
        out.append("icon image changed behind icon_url")
    ov = {s["origin"]: s.get("verified") for s in pinned.get("sites", [])}
    for s in live.get("sites", []):
        if s["origin"] in ov and ov[s["origin"]] != s.get("verified"):
            out.append(f"{s['origin']}: verified {ov[s['origin']]} → {s.get('verified')}")
    return out


def compare_with_pin(doc):
    pin = P.latest_pin()
    if not pin:
        return None
    result = {"pin": pin, "list": [], "drift": {}, "missing_snapshot": False}
    try:
        pinned = json.loads(subprocess.run(["git", "show", f"{pin}:list.json"], check=True,
                                           capture_output=True, text=True, encoding="utf-8").stdout)
        result["list"] = list_diff(pinned, doc)
    except Exception as ex:
        result["list"] = [f"could not read list.json at {pin}: {ex}"]
    path = os.path.join("snapshots", pin, "manifest.json")
    if not os.path.exists(path):
        result["missing_snapshot"] = True
        return result
    with open(path, encoding="utf-8") as f:
        snap = {e["address"]: e for e in json.load(f)["entries"]}
    for e in (x for g in V.GROUPS for x in doc.get(g, [])):
        if e["address"] not in snap:
            continue
        try:
            d = drift(snap[e["address"]], SN.capture(e))
        except Exception as ex:
            d = [f"live state could not be read: {ex}"]
        if d:
            result["drift"][e["name"]] = d
    return result


def report(results, schema_errors, when, cmp=None):
    failing = [r for r in results if r["failures"]]
    lines = [
        f"# Weekly scan {when}",
        "",
        f"{len(results)} entries checked, **{len(failing)} fail** the inclusion criteria "
        "([CRITERIA.md](../blob/main/CRITERIA.md)).",
        "",
        "Automated result: review each finding before acting. A confirmed finding starts the "
        "14-day notice under CRITERIA.md §5. Scope (services and platforms only) is not checked "
        "automatically.",
        "",
    ]
    if schema_errors:
        lines += ["## list.json or exceptions.json is invalid", ""] + [f"- {e}" for e in schema_errors] + [""]
    if cmp is None:
        lines += ["## Changes since the live release", "", "No release yet.", ""]
    else:
        lines += [f"## Changes since release {cmp['pin']}", "", "### list.json", ""]
        lines += [f"- {c}" for c in cmp["list"]] or ["No changes."]
        lines += ["", "### On-ledger metadata, icons and websites", ""]
        if cmp["missing_snapshot"]:
            lines.append(f"No snapshot found for {cmp['pin']}.")
        elif cmp["drift"]:
            lines += ["| Entry | Change |", "|---|---|"]
            for name, items in cmp["drift"].items():
                lines.append(f"| {name} | " + "<br>".join(i.replace("|", "\\|") for i in items) + " |")
        else:
            lines.append("No changes.")
        lines.append("")
    excepted = [r for r in results if r.get("excepted")]
    if excepted:
        lines += ["## Exceptions applied", "", "| Entry | Finding covered by an exception |", "|---|---|"]
        for r in excepted:
            lines.append(f"| {r['name']} | " + "<br>".join(r["excepted"]) + " |")
        lines.append("")
    reconsider = [r for r in results if r.get("reconsider")]
    if reconsider:
        lines += ["## Exceptions to withdraw", "",
                  "These entries have an exception and also fail another rule. Proposal: withdraw the "
                  "exception and handle the entry like any other failing entry (CRITERIA.md §7).", "",
                  "| Entry | Exception | Other findings |", "|---|---|---|"]
        for r in reconsider:
            lines.append(f"| {r['name']} | " + "<br>".join(r["excepted"]) + " | " + "<br>".join(r["failures"]) + " |")
        lines.append("")
    if failing:
        lines += ["## Failing entries", "", "| Entry | Group | Address | Findings |", "|---|---|---|---|"]
        for r in failing:
            lines.append(f"| {r['name']} | {r['group']} | `{r['address']}` | " + "<br>".join(r["failures"]) + " |")
        lines.append("")
    return "\n".join(lines)


def fingerprint(results, schema_errors, cmp):
    """Hash of what the scan found, without timestamps or error texts that vary between runs.

    The weekly workflow comments on the open scan issue only when this changes."""
    def stable(item):
        return "live state could not be read" if item.startswith("live state could not be read") else item
    state = {
        "schema_errors": sorted(schema_errors),
        "failing": {r["address"]: sorted(set(r["rules"])) for r in results if r["failures"]},
        "pin": cmp and cmp["pin"],
        "list": cmp and cmp["list"],
        "drift": cmp and {k: sorted(stable(i) for i in v) for k, v in cmp["drift"].items()},
        "missing_snapshot": cmp and cmp["missing_snapshot"],
    }
    blob = json.dumps(state, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def main(src, dst_json, dst_md):
    with open(src, encoding="utf-8") as f:
        doc = json.load(f)
    schema_errors = V.validate(doc)
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=ACTIVE_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    entries = [e for g in V.GROUPS for e in doc.get(g, [])]
    exceptions, exc_errors = load_exceptions()
    _, hl_errors = check_highlights(doc)
    _, notice_errors = load_notices()
    schema_errors = schema_errors + exc_errors + hl_errors + notice_errors
    use_since = (now - timedelta(days=USE_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = []
    for e in entries:
        r = scan_entry(e, cutoff, use_since)
        apply_exceptions(r, exceptions)
        results.append(r)
        print(("FAIL " if r["failures"] else "ok   ") + r["name"] + "".join("\n     - " + x for x in r["failures"]))
    cmp = compare_with_pin(doc)
    with open(dst_json, "w", encoding="utf-8") as f:
        json.dump({"scanned_at": now.isoformat(timespec="seconds"), "schema_errors": schema_errors,
                   "results": results, "since_pin": cmp}, f, ensure_ascii=False, indent=1)
    with open(dst_md, "w", encoding="utf-8") as f:
        f.write(report(results, schema_errors, now.strftime("%Y-%m-%d"), cmp))
    failing = sum(1 for r in results if r["failures"]) + (1 if schema_errors else 0)
    drifted = len(cmp["drift"]) if cmp else 0
    fp = fingerprint(results, schema_errors, cmp)
    with open(dst_md, "a", encoding="utf-8") as f:
        f.write(f"\n<!-- scan-fingerprint: {fp} -->\n")
    print(f"drift={drifted}")
    print(f"failing={failing}")
    print(f"fingerprint={fp}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:4])
