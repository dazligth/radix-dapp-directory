"""Build the Worker assets (public/) for a pin.

Usage: python tools/build_public.py <pin> [<base_url>]

public/list and public/list.json are the pinned list.json. With a base URL each
entry also gets "iconUrl": the icon from the pin's snapshot, served by the Worker
itself. The field is additive: today's wallets ignore unknown keys (iOS decodes
only its four fields, Android uses ignoreUnknownKeys), so the list stays backward
compatible.

Icons are served content-addressed (/icons/<sha256>.<ext>) with a long cache time.
The icons of the previous pin are kept as well, so a wallet that still has the
previous list cached (Android caches it for 24 hours) does not run into 404s.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pin as P  # noqa: E402
import validate_list as V  # noqa: E402

OUT = "public"


def snapshot_icons(pin):
    """{address: (sha256, source path, ext)} for the icons stored with a pin."""
    base = os.path.join("snapshots", pin)
    with open(os.path.join(base, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    icons = {}
    for e in manifest["entries"]:
        w = e.get("icon_wallet") or {}
        if w.get("file") and w.get("sha256"):
            icons[e["address"]] = (w["sha256"], os.path.join(base, w["file"]), os.path.splitext(w["file"])[1])
    return manifest, icons


def previous_pin(pin):
    older = [t for t in P.existing_pins() if P.key(t) < P.key(pin)]
    return max(older, key=P.key) if older else None


def main(pin, base_url=None):
    with open("list.json", encoding="utf-8") as f:
        doc = json.load(f)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "icons"))
    manifest, icons = snapshot_icons(pin)

    files = {}
    prev = previous_pin(pin)
    if prev and os.path.exists(os.path.join("snapshots", prev, "manifest.json")):
        files.update({sha + ext: src for sha, src, ext in snapshot_icons(prev)[1].values()})
    files.update({sha + ext: src for sha, src, ext in icons.values()})
    for name, src in files.items():
        shutil.copyfile(src, os.path.join(OUT, "icons", name))

    if base_url:
        base_url = base_url.rstrip("/")
        for e in (x for g in V.GROUPS for x in doc[g]):
            if e["address"] in icons:
                sha, _, ext = icons[e["address"]]
                e["iconUrl"] = f"{base_url}/icons/{sha}{ext}"
    errors = V.validate(doc)
    if errors:
        sys.exit("served list is invalid:\n" + "\n".join(errors))
    text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    for name in ("list", "list.json"):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(text)

    os.makedirs(os.path.join(OUT, "snapshot"))
    shutil.copyfile(os.path.join("snapshots", pin, "manifest.json"), os.path.join(OUT, "snapshot", "manifest.json"))
    shutil.copyfile(os.path.join("worker", "_headers"), os.path.join(OUT, "_headers"))
    with open(os.path.join(OUT, "version.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"pin": pin, "commit": os.environ.get("GITHUB_SHA"), "snapshot": "/snapshot/manifest.json",
                   "ledger_state_version": manifest.get("ledger_state_version")}, f)
        f.write("\n")
    with_icon = sum(1 for g in V.GROUPS for x in doc[g] if "iconUrl" in x)
    print(f"public/ built for {pin}: {with_icon} entries with iconUrl, {len(files)} icon files"
          + ("" if base_url else " (no base URL: iconUrl omitted)"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:3])
