"""Snapshot of everything the wallet shows for the entries of list.json.

The wallet takes only the addresses from the list. For each address it loads
name, description and icon_url live from the ledger, and the icon itself
through the image service. A pin therefore records that state, so later
changes by a dApp team (a new icon, a new name, new websites) show up as drift
against the pin.

Per entry the snapshot records:
  - the full on-ledger metadata of the dApp definition
  - sha256 of the bytes behind icon_url (detects a swapped icon behind the same URL)
  - the icon as the wallet's image service returns it, stored as PNG/JPEG
  - verification of every claimed website (radix.json) and the sha256 of each radix.json

Usage: python tools/snapshot.py list.json snapshots/<pin> <pin>
"""
import hashlib
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audit as A  # noqa: E402
import icon_check as I  # noqa: E402
import validate_list as V  # noqa: E402

MAX_BYTES = 5_000_000


def fetch(url, timeout=40):
    req = urllib.request.Request(url, headers={"User-Agent": A.UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(MAX_BYTES + 1), r.headers.get("content-type", "")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def ledger_state():
    return A.gw("/status/gateway-status", {})["ledger_state"]


def capture(entry, icon_dir=None):
    """Live state of one entry. With icon_dir, the image-service icon is stored there."""
    addr = entry["address"]
    md = A.metadata(addr)
    out = {"address": addr, "list_name": entry["name"], "metadata": md}

    icon = md.get("icon_url")
    if icon:
        try:
            data, ctype = fetch(icon)
            out["icon_origin"] = {"sha256": sha256(data), "content_type": ctype, "bytes": len(data)}
        except Exception as ex:
            out["icon_origin"] = {"error": f"{type(ex).__name__}: {str(ex)[:120]}"}
        try:
            data, ctype = fetch(I.wallet_image_url(icon))
            ext = ".jpg" if "jpeg" in ctype else ".png"
            out["icon_wallet"] = {"sha256": sha256(data), "content_type": ctype}
            if icon_dir:
                name = addr + ext
                with open(os.path.join(icon_dir, name), "wb") as f:
                    f.write(data)
                out["icon_wallet"]["file"] = "icons/" + name
        except Exception as ex:
            out["icon_wallet"] = {"error": f"{type(ex).__name__}: {str(ex)[:120]}"}

    sites = []
    for origin in md.get("claimed_websites") or []:
        site = {"origin": origin}
        wk = A.http_check(origin.rstrip("/") + "/.well-known/radix.json")
        site["radix_json_status"] = wk.get("status")
        if wk.get("body"):
            site["radix_json_sha256"] = sha256(wk["body"])
            try:
                j = json.loads(wk["body"].decode("utf-8", "replace"))
                site["verified"] = any(d.get("dAppDefinitionAddress") == addr for d in j.get("dApps", []))
            except ValueError:
                site["verified"] = False
        else:
            site["verified"] = False
        sites.append(site)
    out["sites"] = sites
    return out


def main(src, outdir, pin):
    with open(src, encoding="utf-8") as f:
        doc = json.load(f)
    errors = V.validate(doc)
    if errors:
        sys.exit("list.json is invalid:\n" + "\n".join(errors))
    icon_dir = os.path.join(outdir, "icons")
    os.makedirs(icon_dir, exist_ok=True)
    state = ledger_state()
    entries = []
    for e in (x for g in V.GROUPS for x in doc[g]):
        entries.append(capture(e, icon_dir))
        print("captured", e["name"])
    manifest = {
        "pin": pin,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "ledger_state_version": state.get("state_version"),
        "list_sha256": V.canonical_sha256(doc),
        "entries": entries,
    }
    with open(os.path.join(outdir, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"snapshot {pin}: {len(entries)} entries, ledger state {state.get('state_version')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:4])
