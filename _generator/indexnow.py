#!/usr/bin/env python3
"""배포 후 실행: 네이버·빙에 IndexNow로 전체 URL 변경을 알립니다.  python3 indexnow.py"""
import json, re, urllib.request, os
from build import SITE_URL, INDEXNOW_KEY
here = os.path.dirname(os.path.abspath(__file__))
urls = re.findall(r"<loc>(.*?)</loc>", open(os.path.join(here, "..", "sitemap.xml"), encoding="utf-8").read())
host = SITE_URL.split("//")[1]
for ep in ("https://searchadvisor.naver.com/indexnow", "https://api.indexnow.org/indexnow"):
    for i in range(0, len(urls), 1000):
        body = json.dumps({"host": host, "key": INDEXNOW_KEY, "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt", "urlList": urls[i:i + 1000]}).encode()
        req = urllib.request.Request(ep, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            print(ep, urllib.request.urlopen(req, timeout=30).status)
        except Exception as e:
            print(ep, "실패:", e)
