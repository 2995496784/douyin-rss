#!/usr/bin/env python3
"""Update Douyin RSS items: discover latest works (no login), enrich each
with publish time / play URL / cover from its share page, merge into
items.json (retain latest 30), regenerate feed.xml + play.html.
Prints JSON summary: total, new_ids, newest title/date.
"""
import json, re, subprocess, sys, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
SEC_UID = "MS4wLjABAAAAV9d7Sz2k0Dlln_reBA49M9c3qOM3O6oLJrTXtR44UTUxXNfYwQzBaaZbGnF6cMbG"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
CST = timezone(timedelta(hours=8))

sys.path.insert(0, str(BASE))
from fetch_latest import fetch_latest

def enrich(aid: str) -> dict:
    req = urllib.request.Request(f"https://www.iesdouyin.com/share/video/{aid}/", headers={"User-Agent": UA})
    text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    m = re.search(r"window\._ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", text, re.S)
    if not m:
        raise RuntimeError(f"no _ROUTER_DATA for {aid}")
    data = json.loads(m.group(1))
    item = data["loaderData"]["video_(id)/page"]["videoInfoRes"]["item_list"][0]
    if str(item.get("aweme_id")) != aid:
        raise RuntimeError(f"aweme_id mismatch for {aid}")
    if (item.get("author") or {}).get("sec_uid") != SEC_UID:
        raise RuntimeError(f"author mismatch for {aid}")
    video = item.get("video") or {}
    play = ((video.get("play_addr") or {}).get("url_list") or [None])[0]
    cover = ((video.get("cover") or {}).get("url_list") or [None])[0]
    if not play:
        raise RuntimeError(f"no play_addr for {aid}")
    pub = datetime.fromtimestamp(int(item["create_time"]), CST).isoformat()
    return {
        "title": item.get("desc") or "",
        "link": f"https://www.douyin.com/video/{aid}",
        "guid": f"douyin-{aid}",
        "pub_date": pub,
        "video_url": play,
        "cover_url": cover or "",
    }

def main():
    latest = fetch_latest()
    if not latest:
        raise RuntimeError("latest list empty")
    items_path = BASE / "items.json"
    old = json.loads(items_path.read_text(encoding="utf-8")) if items_path.exists() else []
    old_by_guid = {it["guid"]: it for it in old}
    merged = dict(old_by_guid)
    new_ids = []
    for entry in latest:
        aid = entry["aweme_id"]
        guid = f"douyin-{aid}"
        if guid not in old_by_guid:
            new_ids.append(aid)
        merged[guid] = enrich(aid)
    items = sorted(merged.values(), key=lambda x: x["pub_date"], reverse=True)[:30]
    items_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run([sys.executable, str(BASE / "generate_feed.py")], check=True)
    print(json.dumps({
        "total": len(items),
        "latest_discovered": len(latest),
        "new_ids": new_ids,
        "newest_title": items[0]["title"],
        "newest_pub_date": items[0]["pub_date"],
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
