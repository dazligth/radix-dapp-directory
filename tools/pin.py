"""Create a pin: snapshot, commit and tag. Pushing stays a manual step.

Usage: python tools/pin.py v2026.12.14
Then:  git push origin main v2026.12.14   (the tag push deploys the pin)

A pin is a tag vYYYY.MM.DD (.N for a second pin on the same day). It must be
newer than every existing pin; only the newest pin goes live.
"""
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snapshot as S  # noqa: E402
import validate_list as V  # noqa: E402

TAG = re.compile(r"^v(\d{4})\.(\d{2})\.(\d{2})(?:\.(\d+))?$")


def key(tag):
    m = TAG.match(tag)
    return tuple(int(x or 0) for x in m.groups())


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def existing_pins():
    return [t for t in git("tag", "--list", "v*").splitlines() if TAG.match(t)]


def latest_pin():
    pins = existing_pins()
    return max(pins, key=key) if pins else None


def main(tag):
    if not TAG.match(tag):
        sys.exit(f"{tag}: a pin must look like vYYYY.MM.DD or vYYYY.MM.DD.N")
    last = latest_pin()
    if last and key(tag) <= key(last):
        sys.exit(f"{tag} is not newer than the latest pin {last}")
    if git("status", "--porcelain", "--", "list.json"):
        sys.exit("list.json has uncommitted changes: commit them first")
    with open("list.json", encoding="utf-8") as f:
        errors = V.validate(json.load(f))
    if errors:
        sys.exit("list.json is invalid:\n" + "\n".join(errors))
    outdir = os.path.join("snapshots", tag)
    if os.path.exists(outdir):
        sys.exit(f"{outdir} already exists")
    S.main("list.json", outdir, tag)
    git("add", "--", outdir)
    git("commit", "-m", f"Pin {tag}: snapshot of list.json and on-ledger state")
    git("tag", "-a", tag, "-m", f"Pin {tag}")
    print(f"\nPinned {tag}. Review the snapshot, then deploy with:\n  git push origin main {tag}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
