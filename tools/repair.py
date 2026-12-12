import json, sys
sys.path.insert(0, sys.argv[2])
import audit as A
p = sys.argv[1]
r = json.load(open(p, encoding="utf-8"))
for x in r:
    if x.get("def_error"):
        x["def_last_tx"] = A.last_tx(x["address"])
        hs, cp = A.count_since(x["address"], A.CAP_DEF)
        x["def_tx_2026"], x["def_tx_2026_capped"] = len(hs), cp
        del x["def_error"]; print("fixed def", x["name"])
    errs = x.get("comp_errors") or []
    if not errs:
        continue
    left = []
    for e in errs:
        c = e.split(":")[0]
        try:
            lt = A.last_tx(c)
            if lt and (not x["comp_last_tx"] or lt > x["comp_last_tx"]):
                x["comp_last_tx"] = lt
            if lt and lt >= A.YEAR_START:
                hs, cp = A.count_since(c, A.CAP_COMP)
                # Union nicht moeglich (Hashes nicht gespeichert) -> Summe als Naeherung, markiert
                x["comp_tx_2026"] += len(hs)
                x["comp_tx_2026_capped"] = x["comp_tx_2026_capped"] or cp
                x["comp_active_2026"] += 1
                x["comp_sum_approx"] = True
            print("fixed comp", x["name"], c, lt)
        except Exception as ex:
            left.append(e); print("still failing", x["name"], c, ex)
    x["comp_errors"] = left
json.dump(r, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
