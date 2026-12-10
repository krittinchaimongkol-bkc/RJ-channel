#!/usr/bin/env python3
"""List / download photos from a news article (owner accepts the risk; always credit the outlet).
  list: python3 newsimg.py list URL
  get:  python3 newsimg.py get IMG_URL out.jpg "credit text"   (writes out.jpg.json)"""
import sys, re, json, html, urllib.request, urllib.parse
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
def fetch(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
if sys.argv[1] == "list":
    u = sys.argv[2]; s = fetch(u).decode("utf-8", "ignore")
    title = html.unescape((re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)', s) or re.search(r"<title>(.*?)</title>", s, re.S)).group(1)).strip()
    imgs = re.findall(r'<meta[^>]+property="og:image"[^>]+content="([^"]+)"', s)
    imgs += [x for x in re.findall(r'(?:src|data-src|srcset)="(https?://[^" ,]+\.(?:jpe?g|png|webp)[^" ,]*)', s)]
    seen = []
    for x in imgs:
        x = html.unescape(x)
        if x in seen or re.search(r"logo|icon|avatar|banner|ads?/|sprite|placeholder", x, re.I): continue
        seen.append(x)
    print("TITLE:", title); [print(x) for x in seen[:25]]
else:
    url, out, credit = sys.argv[2], sys.argv[3], sys.argv[4]
    open(out, "wb").write(fetch(url))
    json.dump(dict(url=url, credit=credit, license="news photo, credited"), open(out + ".json", "w", encoding="utf-8"), ensure_ascii=False)
    print("saved", out)
