#!/usr/bin/env python3
"""Generate RSS 2.0 feed + player page for Douyin account 珂姬与科技.

Reads items.json next to this script: a list of dicts with keys
  title, link (Douyin video page URL), guid, pub_date (ISO 8601 with tz),
  video_url (direct playwm URL), cover_url (optional), video_length (optional)
Writes feed.xml and play.html next to this script.

Inoreader web strips inline <video> from feed content, so each item links to
play.html?id=<aweme_id> on GitHub Pages; clicking the item/cover in the reader
opens the player page, where the video plays directly.
"""
import json
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

BASE = Path(__file__).resolve().parent
SITE = "https://2995496784.github.io/douyin-rss"
FEED_URL = f"{SITE}/feed.xml"
CHANNEL_TITLE = "抖音 - 珂姬与科技"
CHANNEL_LINK = (
    "https://www.douyin.com/user/"
    "MS4wLjABAAAAV9d7Sz2k0Dlln_reBA49M9c3qOM3O6oLJrTXtR44UTUxXNfYwQzBaaZbGnF6cMbG"
)
CHANNEL_DESC = "抖音账号「珂姬与科技」的视频更新，点击条目打开播放页观看。"


def aweme_id(it: dict) -> str:
    return it["guid"].removeprefix("douyin-")


def player_url(it: dict) -> str:
    return f"{SITE}/play.html?id={aweme_id(it)}"


def item_xml(it: dict) -> str:
    title = escape(it["title"])
    link = escape(player_url(it))
    guid = escape(it["guid"])
    pub = format_datetime(datetime.fromisoformat(it["pub_date"]))
    cover = it.get("cover_url") or ""
    img = f'<img src={quoteattr(cover)} alt={quoteattr(it["title"])}>' if cover else ""
    body = f'<a href={quoteattr(player_url(it))}>{img}</a><p><a href={quoteattr(player_url(it))}>▶ 点击播放</a></p>'
    return f"""    <item>
      <title>{title}</title>
      <link>{link}</link>
      <guid isPermaLink="false">{guid}</guid>
      <pubDate>{pub}</pubDate>
      <description>{escape(body)}</description>
      <content:encoded><![CDATA[{body}]]></content:encoded>
    </item>"""


def play_page(items: list) -> str:
    videos = {
        aweme_id(it): {
            "title": it["title"],
            "src": it["video_url"],
            "origin": it["link"],
        }
        for it in items
    }
    videos_json = json.dumps(videos, ensure_ascii=False, indent=2)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>抖音 - 珂姬与科技</title>
<style>
  body {{ margin: 0; background: #111; color: #eee; font-family: sans-serif; }}
  main {{ max-width: 960px; margin: 0 auto; padding: 16px; }}
  video {{ width: 100%; max-height: 80vh; background: #000; }}
  h1 {{ font-size: 18px; line-height: 1.5; }}
  a {{ color: #8ab4f8; }}
</style>
</head>
<body>
<main>
  <h1 id="title">加载中…</h1>
  <video id="player" controls playsinline preload="metadata"></video>
  <p><a id="origin" href="#" target="_blank" rel="noopener">在抖音打开原视频</a></p>
</main>
<script>
const VIDEOS = {videos_json};
const id = new URLSearchParams(location.search).get("id");
const v = VIDEOS[id] || Object.values(VIDEOS)[0];
document.title = v.title;
document.getElementById("title").textContent = v.title;
document.getElementById("player").src = v.src;
document.getElementById("origin").href = v.origin;
</script>
</body>
</html>
"""


def main() -> None:
    items = json.loads((BASE / "items.json").read_text(encoding="utf-8"))
    items.sort(key=lambda x: x["pub_date"], reverse=True)
    now = format_datetime(datetime.now().astimezone())
    items_xml = "\n".join(item_xml(it) for it in items)
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
     xmlns:atom="http://www.w3.org/2005/Atom"
     xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>{escape(CHANNEL_TITLE)}</title>
    <link>{escape(CHANNEL_LINK)}</link>
    <description>{escape(CHANNEL_DESC)}</description>
    <language>zh-CN</language>
    <atom:link href="{FEED_URL}" rel="self" type="application/rss+xml" />
    <lastBuildDate>{now}</lastBuildDate>
{items_xml}
  </channel>
</rss>
"""
    (BASE / "feed.xml").write_text(feed, encoding="utf-8")
    (BASE / "play.html").write_text(play_page(items), encoding="utf-8")
    print(f"wrote feed.xml and play.html with {len(items)} items")


if __name__ == "__main__":
    main()
