"""Validate list.json before it goes live.

The iOS wallet decodes the whole list in one go: one malformed entry, an invalid
address or a duplicate address breaks the entire directory. This check rejects
everything the wallets cannot decode, plus the formal parts of CRITERIA.md, including
the maximum number of entries.

Usage: python tools/validate_list.py list.json
Exit code 0 = valid, 1 = invalid.
"""
import json
import re
import sys

GROUPS = ("highlighted", "others")
MAX_ENTRIES = 50  # CRITERIA.md §1; to be agreed with the wallet maintainers
CATEGORIES = {"defi", "utility", "dao", "nft", "meme"}
ADDRESS = re.compile(r"^account_rdx1[02-9ac-hj-np-z]+$")
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
BECH32M_CONST = 0x2BC830A3


def _polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        top = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if (top >> i) & 1 else 0
    return chk


def valid_bech32m(address):
    hrp, _, data = address.rpartition("1")
    if not hrp or len(data) < 6:
        return False
    values = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    values += [CHARSET.index(c) for c in data]
    return _polymod(values) == BECH32M_CONST


def canonical_sha256(doc):
    """Hash of the list content, independent of formatting and line endings."""
    import hashlib
    text = json.dumps(doc, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def validate(doc):
    errors = []
    if not isinstance(doc, dict):
        return ["top level must be an object"]
    extra = set(doc) - set(GROUPS)
    if extra:
        errors.append(f"unknown top-level keys: {sorted(extra)}")
    seen = {}
    for group in GROUPS:
        entries = doc.get(group)
        if not isinstance(entries, list):
            errors.append(f"'{group}' must be a list")
            continue
        for i, e in enumerate(entries):
            where = f"{group}[{i}]"
            if not isinstance(e, dict):
                errors.append(f"{where}: must be an object")
                continue
            name = e.get("name")
            where = f"{group}[{i}] {name!r}"
            if not isinstance(name, str) or not name.strip() or name != name.strip():
                errors.append(f"{where}: name must be a non-empty string without surrounding spaces")
            if isinstance(name, str) and "�" in name:
                errors.append(f"{where}: name contains a replacement character (broken encoding)")
            addr = e.get("address")
            if not isinstance(addr, str) or not ADDRESS.match(addr) or not valid_bech32m(addr):
                errors.append(f"{where}: address is not a valid mainnet account address")
            elif addr in seen:
                errors.append(f"{where}: duplicate address (also in {seen[addr]})")
            else:
                seen[addr] = where
            tags = e.get("tags")
            if not isinstance(tags, list) or not all(isinstance(t, str) and t.strip() for t in tags):
                errors.append(f"{where}: tags must be a list of non-empty strings")
            if e.get("category") != group:
                errors.append(f"{where}: category must be '{group}'")
            cat = e.get("dAppCategory")
            if not isinstance(cat, str) or cat.lower() not in CATEGORIES:
                errors.append(f"{where}: dAppCategory must be one of {sorted(CATEGORIES)} (any case)")
            icon = e.get("iconUrl")
            if icon is not None and (not isinstance(icon, str) or not icon.startswith("https://")):
                errors.append(f"{where}: iconUrl must be an https URL")
            unknown = set(e) - {"name", "address", "tags", "category", "dAppCategory", "iconUrl"}
            if unknown:
                errors.append(f"{where}: unknown keys {sorted(unknown)}")
    total = sum(len(doc[g]) for g in GROUPS if isinstance(doc.get(g), list))
    if total > MAX_ENTRIES:
        errors.append(f"the list has {total} entries; at most {MAX_ENTRIES} are allowed (CRITERIA.md §1)")
    return errors


def main(path):
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as ex:
        print(f"FAIL {path}: {ex}")
        return 1
    errors = validate(doc)
    for err in errors:
        print("FAIL", err)
    if errors:
        return 1
    total = sum(len(doc[g]) for g in GROUPS)
    print(f"ok   {path}: {len(doc['highlighted'])} highlighted, {len(doc['others'])} others, {total} entries")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "list.json"))
