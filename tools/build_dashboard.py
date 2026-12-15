"""Builds the curation dashboard for GitHub Pages.

The dashboard shows the live release (pin) and, in the same view, what would change with the next one:
  - list.json changes on main since the pin (added, removed, changed),
  - entries that fail the criteria in the latest scan (would be removed unless fixed),
  - on-ledger drift since the pin's snapshot,
  - open proposals (pull requests labelled "proposal", from dApp requests).

Usage: python tools/build_dashboard.py <scan.json> <proposals.json> <outdir> [public_base_url]
  proposals.json: output of `gh pr list --label proposal --json number,title,url`; the pull
  requests' heads must be fetched as refs/remotes/pr/<number>.
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit as A  # noqa: E402
import pin as P  # noqa: E402
import scan as SC  # noqa: E402
import validate_list as V  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELDS = ("name", "category", "dAppCategory", "tags")


def git_json(ref, path):
    out = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, check=True,
                         capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(out)


def index(doc):
    return {e["address"]: e for g in V.GROUPS for e in doc.get(g, [])}


def field_changes(old, new):
    return [{"field": k, "from": old.get(k), "to": new.get(k)} for k in FIELDS if old.get(k) != new.get(k)]


def image_service(url):
    if not url:
        return None
    u = f"https://image-service.radixdlt.com/?imageOrigin={quote(url, safe='')}&imageSize=256x256"
    if url.lower().endswith(".svg") or url.startswith("data:image/svg"):
        u += "&format=png"
    return u


def main(scan_path, proposals_path, outdir, public_base_url=""):
    pin = P.latest_pin()
    if not pin:
        sys.exit("no pin yet")
    pinned = git_json(pin, "list.json")
    manifest = git_json(pin, f"snapshots/{pin}/manifest.json")
    snap = {e["address"]: e for e in manifest["entries"]}
    with open(os.path.join(ROOT, "list.json"), encoding="utf-8") as f:
        current = json.load(f)
    with open(scan_path, encoding="utf-8") as f:
        scan = json.load(f)
    with open(proposals_path, encoding="utf-8") as f:
        prs = json.load(f)

    os.makedirs(os.path.join(outdir, "icons"), exist_ok=True)
    old, new = index(pinned), index(current)
    results = {r["address"]: r for r in scan.get("results", [])}
    drift = (scan.get("since_pin") or {}).get("drift", {})
    highlights, _ = SC.check_highlights(current, os.path.join(ROOT, "highlights.json"))
    notices, _ = SC.load_notices(os.path.join(ROOT, "notices.json"))

    entries, live_md = {}, {}

    def metadata_for(addr):
        if addr in snap:
            return snap[addr].get("metadata", {})
        if addr not in live_md:
            try:
                live_md[addr] = A.metadata(addr)
            except Exception:
                live_md[addr] = {}
        return live_md[addr]

    def card(addr, e):
        md = metadata_for(addr)
        s = snap.get(addr, {})
        icon, pinned_icon = None, False
        wallet = s.get("icon_wallet") or {}
        if wallet.get("file"):
            src = os.path.join(ROOT, "snapshots", pin, wallet["file"])
            name = os.path.basename(wallet["file"])
            shutil.copyfile(src, os.path.join(outdir, "icons", name))
            icon, pinned_icon = f"icons/{name}", True
        else:
            icon = image_service(md.get("icon_url"))
        sites = s.get("sites") or [{"origin": x["origin"], "verified": x["verified"]}
                                   for x in results.get(addr, {}).get("sites", [])]
        return {"address": addr, "name": e["name"], "group": e["category"], "dAppCategory": e["dAppCategory"],
                "tags": e.get("tags", []), "md_name": md.get("name"), "description": md.get("description"),
                "icon": icon, "icon_pinned": pinned_icon,
                "sites": [{"origin": x["origin"], "verified": bool(x.get("verified"))} for x in sites],
                "in_pin": addr in old, "marks": [],
                "components": results.get(addr, {}).get("components"),
                "use_30d": results.get(addr, {}).get("use_30d"),
                "use_capped": results.get(addr, {}).get("use_capped", False),
                # read-only tools: their component transactions say nothing about use (CRITERIA.md §3)
                "read_only": "activity" in results.get(addr, {}).get("excepted_rules", [])}

    for addr, e in old.items():
        entries[addr] = card(addr, e)
    for addr, e in new.items():
        if addr not in old:
            c = card(addr, e)
            c["marks"].append({"kind": "added", "text": "added since the live release"})
            entries[addr] = c
    for addr, c in entries.items():
        if c["in_pin"] and addr not in new:
            c["marks"].append({"kind": "removed", "text": "removed since the live release"})
        elif c["in_pin"]:
            ch = field_changes(old[addr], new[addr])
            if ch:
                c["marks"].append({"kind": "changed", "text": "changed since the live release", "changes": ch})
                c["next"] = {k: new[addr].get(k) for k in FIELDS}
        r = results.get(addr)
        if r and r.get("failures") and addr in new:
            c["marks"].append({"kind": "fails", "text": "fails the inclusion criteria: removed with the next release "
                               "unless fixed (CRITERIA.md §5)", "findings": r["failures"]})
        if addr in notices:
            c["notice"] = {"text": notices[addr]["notice"], "source": notices[addr]["source"]}
        if addr in highlights and c["group"] == "highlighted":
            c["highlight"] = highlights[addr]
        if r and r.get("excepted"):
            c["exceptions"] = r["excepted"]
            if r.get("reconsider"):
                c["marks"].append({"kind": "fails", "text": "has an exception but fails another rule: "
                                   "proposal to withdraw the exception (CRITERIA.md §7)", "findings": r["failures"]})
        d = drift.get(c["name"]) or drift.get(new.get(addr, {}).get("name", ""))
        if d:
            c["marks"].append({"kind": "drift", "text": "on-ledger state changed since the live release", "findings": d})

    proposals = []
    for pr in prs:
        try:
            head = git_json(f"refs/remotes/pr/{pr['number']}", "list.json")
        except Exception as ex:
            proposals.append({"number": pr["number"], "title": pr["title"], "url": pr["url"], "error": str(ex)})
            continue
        hidx = index(head)
        proposals.append({"number": pr["number"], "title": pr["title"], "url": pr["url"]})
        ref = {"number": pr["number"], "url": pr["url"]}
        for addr, e in hidx.items():
            if addr not in new:
                c = entries.get(addr) or card(addr, e)
                c["marks"].append({"kind": "proposed", "text": "proposed: add", "pr": ref})
                c.setdefault("next", {k: e.get(k) for k in FIELDS})
                entries[addr] = c
            else:
                ch = field_changes(new[addr], e)
                if ch:
                    entries[addr]["marks"].append({"kind": "proposed", "text": "proposed: change", "pr": ref,
                                                   "changes": ch})
        for addr in new.keys() - hidx.keys():
            entries[addr]["marks"].append({"kind": "proposed", "text": "proposed: remove", "pr": ref})

    data = {
        "built_at": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "scanned_at": scan.get("scanned_at"),
        "pin": pin, "pin_created_at": manifest.get("created_at"),
        "ledger_state_version": manifest.get("ledger_state_version"),
        "endpoint": (public_base_url.rstrip("/") + "/list") if public_base_url else None,
        "schema_errors": scan.get("schema_errors", []),
        "proposals": proposals,
        "max_entries": V.MAX_ENTRIES,
        "entries": sorted(entries.values(), key=lambda c: (c["group"] != "highlighted", c["name"].lower())),
    }
    with open(os.path.join(ROOT, "dashboard", "template.html"), encoding="utf-8") as f:
        page = f.read()
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(outdir, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(page.replace("/*DATA*/", blob))
    if os.path.isdir(os.path.join(ROOT, "review")):
        shutil.copytree(os.path.join(ROOT, "review"), os.path.join(outdir, "review"), dirs_exist_ok=True)
    marked = sum(1 for c in data["entries"] if c["marks"])
    print(f"dashboard: pin {pin}, {len(data['entries'])} entries, {marked} marked, {len(proposals)} proposals")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:5])
