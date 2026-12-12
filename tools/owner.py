import json, sys
sys.path.insert(0, sys.argv[2])
import audit as A
p = sys.argv[1]
r = json.load(open(p, encoding="utf-8"))
for x in r:
    a = x["address"]
    body = {"accounts_with_manifest_owner_method_calls": [a], "order": "Desc", "limit_per_page": 100, "kind_filter": "User"}
    res = A.gw("/stream/transactions", body)
    items = res["items"]
    x["owner_last_tx"] = items[0]["confirmed_at"] if items else None
    x["owner_tx_2026"] = sum(1 for t in items if t["confirmed_at"] >= A.YEAR_START)
    x["owner_tx_2026_capped"] = x["owner_tx_2026"] == 100
    print(f'{x["name"][:20]:20} owner_last={(x["owner_last_tx"] or "-")[:10]} owner26={x["owner_tx_2026"]}'.encode("ascii","replace").decode())
json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
