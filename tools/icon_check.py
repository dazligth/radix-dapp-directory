"""Check each dApp's on-ledger icon_url the way the Radix Wallet loads it.

The wallet never fetches icon_url directly: it asks the image service
(sargon make_image_url): https://image-service.radixdlt.com/?imageOrigin=<url>
&imageSize=WxH (min. 64), plus &format=png for SVG. If the service returns no
image, the wallet shows no icon.

Usage: python tools/icon_check.py data/audit-2026-12-12.json [data/new-dapps-2026-12-12.json ...]
"""
import json, sys, urllib.parse, urllib.request

SERVICE = "https://image-service.radixdlt.com/"


def wallet_image_url(url, size=256):  # Android requests dApp icons at 256x256
    q = "imageOrigin=" + urllib.parse.quote(url, safe="") + f"&imageSize={size}x{size}"
    if url.lower().endswith(".svg") or url.startswith("data:image/svg"):
        q += "&format=png"
    return SERVICE + "?" + q


def check(url):
    req = urllib.request.Request(wallet_image_url(url), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            ctype = r.headers.get("content-type", "")
            return r.status == 200 and ctype.startswith("image/"), f"{r.status} {ctype}"
    except Exception as ex:
        return False, f"{getattr(ex, 'code', 'ERR')} {str(ex)[:60]}"


def main(paths):
    sys.stdout.reconfigure(encoding="utf-8")
    for p in paths:
        for e in json.load(open(p, encoding="utf-8")):
            u = e.get("icon_url")
            ok, st = check(u) if u else (False, "no icon_url")
            print(f"{'ok  ' if ok else 'FAIL'} {e.get('name', '')[:30]:30} {st:28} {u or ''}")


if __name__ == "__main__":
    main(sys.argv[1:])
