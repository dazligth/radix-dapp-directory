"""dApp directory audit: metadata, URL checks, activity (Gateway API, mainnet).

Usage: python -I audit.py <list.json> <out.json>
"""
import json
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

GW = "https://mainnet.radixdlt.com"
YEAR_START = "2026-01-01T00:00:00Z"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CAP_DEF = 2000        # max. counted 2026 transactions for the dApp definition account
CAP_COMP = 500        # max. counted 2026 transactions per component
MAX_COMPONENTS = 25


def gw(path, body, tries=6):
    data = json.dumps(body).encode()
    for i in range(tries):
        req = urllib.request.Request(GW + path, data=data, headers={"Content-Type": "application/json", "User-Agent": "dapp-directory-audit"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                time.sleep(2 * (i + 1))
                continue
            raise RuntimeError(f"{path} HTTP {e.code}: {e.read()[:300]!r}")
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"{path} failed after retries")


def md_value(item):
    t = item["value"]["typed"]
    if "values" in t:
        return t["values"]
    return t.get("value")


def metadata(addr):
    r = gw("/state/entity/details", {"addresses": [addr]})
    it = r["items"][0]
    md = {m["key"]: md_value(m) for m in it.get("metadata", {}).get("items", [])}
    cursor = it.get("metadata", {}).get("next_cursor")
    while cursor:
        p = gw("/state/entity/page/metadata", {"address": addr, "cursor": cursor})
        for m in p["items"]:
            md[m["key"]] = md_value(m)
        cursor = p.get("next_cursor")
    return md


def last_tx(entity):
    r = gw("/stream/transactions", {"affected_global_entities_filter": [entity], "order": "Desc", "limit_per_page": 1, "kind_filter": "User"})
    if r["items"]:
        return r["items"][0].get("confirmed_at")
    return None


def count_since(entity, cap):
    """Counts user transactions since YEAR_START (newest first, up to cap). Returns (set(hashes), capped)."""
    hashes = set()
    cursor = None
    while True:
        body = {"affected_global_entities_filter": [entity], "order": "Desc", "limit_per_page": 100, "kind_filter": "User"}
        if cursor:
            body["cursor"] = cursor
        r = gw("/stream/transactions", body)
        for t in r["items"]:
            if (t.get("confirmed_at") or "") < YEAR_START:
                return hashes, False
            hashes.add(t.get("intent_hash") or t.get("state_version"))
            if len(hashes) >= cap:
                return hashes, True
        cursor = r.get("next_cursor")
        if not cursor:
            return hashes, False


def http_check(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(400_000)
            return {"status": r.status, "final_url": r.geturl(), "body": body}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "final_url": url, "body": b""}
    except Exception as e:
        return {"status": None, "error": f"{type(e).__name__}: {str(e)[:120]}", "final_url": url, "body": b""}


def check_site(origin, dapp_def):
    res = {"origin": origin}
    h = http_check(origin)
    res.update({k: v for k, v in h.items() if k != "body"})
    wk = http_check(origin.rstrip("/") + "/.well-known/radix.json")
    res["well_known_status"] = wk["status"]
    ok = False
    if wk["status"] == 200 and wk["body"]:
        try:
            j = json.loads(wk["body"].decode("utf-8", "replace"))
            ok = any(d.get("dAppDefinitionAddress") == dapp_def for d in j.get("dApps", []))
        except Exception:
            res["well_known_status"] = "200 (kein JSON)"
    res["well_known_lists_dapp"] = ok
    return res


def audit(entry):
    try:
        return _audit(entry)
    except Exception as e:
        return {"name": entry["name"], "address": entry["address"], "category": entry["category"], "error": str(e)}


def _audit(entry):
    addr = entry["address"]
    out = {"name": entry["name"], "address": addr, "category": entry["category"], "dAppCategory": entry.get("dAppCategory"), "tags": entry.get("tags")}
    try:
        md = metadata(addr)
    except Exception as e:
        out["error"] = str(e)
        return out
    out["md_name"] = md.get("name")
    out["md_description"] = md.get("description")
    out["account_type"] = md.get("account_type")
    out["icon_url"] = md.get("icon_url")
    out["info_url"] = md.get("info_url")
    websites = md.get("claimed_websites") or []
    entities = md.get("claimed_entities") or []
    out["claimed_websites"] = websites
    out["claimed_entities_n"] = len(entities)
    out["sites"] = [check_site(w, addr) for w in websites]
    if out["info_url"] and out["info_url"] not in websites:
        h = http_check(out["info_url"])
        out["info_url_check"] = {k: v for k, v in h.items() if k != "body"}
    if out["icon_url"]:
        h = http_check(out["icon_url"])
        out["icon_status"] = h["status"]
    # Activity of the dApp definition account
    try:
        out["def_last_tx"] = last_tx(addr)
        hs, capped = count_since(addr, CAP_DEF)
    except Exception as e:
        out["def_error"] = str(e); hs, capped = set(), None
    out["def_tx_2026"] = len(hs)
    out["def_tx_2026_capped"] = capped
    # Activity of the claimed components
    comps = [e for e in entities if e.startswith("component_")][:MAX_COMPONENTS]
    out["components_checked"] = len(comps)
    out["components_total"] = sum(1 for e in entities if e.startswith("component_"))
    comp_last = []
    all_h = set()
    any_capped = False
    errs = []
    for c in comps:
        try:
            lt = last_tx(c)
            comp_last.append((c, lt))
            if lt and lt >= YEAR_START:
                h2, cp = count_since(c, CAP_COMP)
                all_h |= h2
                any_capped |= cp
        except Exception as e:
            errs.append(f"{c}: {e}")
    out["comp_errors"] = errs
    out["comp_last_tx"] = max((lt for _, lt in comp_last if lt), default=None)
    out["comp_tx_2026"] = len(all_h)
    out["comp_tx_2026_capped"] = any_capped
    out["comp_active_2026"] = sum(1 for _, lt in comp_last if lt and lt >= YEAR_START)
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    d = json.load(open(src, encoding="utf-8"))
    entries = d["highlighted"] + d["others"]
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(audit, entries))
    json.dump(results, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("done", len(results))


if __name__ == "__main__":
    main()
