#!/usr/bin/env python3
"""Search / download Wikimedia Commons media with license info.
  search: python3 commons.py search "query" [n] [video]
  get:    python3 commons.py get "File:Name.jpg" out_path   -> also writes out_path.json (credit)
Allowed licenses: public domain, CC0, CC BY (any version). ShareAlike/NC/ND are rejected."""
import json, sys, re, urllib.request, urllib.parse, html, time
UA = {"User-Agent": "ThaiShortsMediaFetcher/1.0 (video research tool)"}
API = "https://commons.wikimedia.org/w/api.php"
def call(**p):
    p.update(format="json")
    for i in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(API + "?" + urllib.parse.urlencode(p), headers=UA), timeout=30))
        except urllib.error.HTTPError as e:
            if e.code == 429: time.sleep(3 * (i + 1)); continue
            raise
    raise SystemExit('commons API rate-limited, retry later')
def ok_license(l):
    l = (l or "").lower()
    if any(x in l for x in ["sa", "nc", "nd"]) and "cc" in l: return False
    return l.startswith("public domain") or l.startswith("pd") or l.startswith("cc0") or l.startswith("cc by") or "no restrictions" in l
def strip(s): return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()
def info(titles, width=1280):
    time.sleep(1)
    r = call(action="query", titles="|".join(titles), prop="imageinfo", iiprop="url|extmetadata|size|mime", iiurlwidth=width)
    out = []
    for pg in r["query"]["pages"].values():
        if "imageinfo" not in pg: continue
        ii = pg["imageinfo"][0]; m = ii.get("extmetadata", {})
        g = lambda k: strip(m.get(k, {}).get("value", ""))
        out.append(dict(title=pg["title"], url=ii["url"], thumb=ii.get("thumburl", ii["url"]), mime=ii["mime"],
                        w=ii.get("width"), h=ii.get("height"), license=g("LicenseShortName"), artist=g("Artist")[:120],
                        credit=g("Credit")[:120], desc=g("ImageDescription")[:160], date=g("DateTimeOriginal")[:40],
                        page="https://commons.wikimedia.org/wiki/" + urllib.parse.quote(pg["title"].replace(" ", "_"))))
    return out
if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "search":
        q = sys.argv[2]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 12
        ft = "filetype:video" if len(sys.argv) > 4 else "filetype:bitmap"
        r = call(action="query", list="search", srsearch=f"{q} {ft}", srnamespace=6, srlimit=n)
        titles = [x["title"] for x in r["query"]["search"]]
        for x in info(titles) if titles else []:
            flag = "OK " if ok_license(x["license"]) else "NO "
            print(flag, x["license"][:18].ljust(18), f'{x["w"]}x{x["h"]}', x["title"][:90], "|", x["desc"][:80])
    elif cmd == "get":
        x = info([sys.argv[2]])[0]
        if not ok_license(x["license"]): sys.exit("license not allowed: " + x["license"])
        src = x["url"] if x["mime"].startswith("video") else x["thumb"]
        open(sys.argv[3], "wb").write(urllib.request.urlopen(urllib.request.Request(src, headers=UA), timeout=120).read())
        json.dump(x, open(sys.argv[3] + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("saved", sys.argv[3], x["license"], x["artist"][:60])
