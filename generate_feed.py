#!/usr/bin/env python3
"""Generate RSS 2.0 feed for Douyin account 珂姬与科技.

Reads items.json next to this script: a list of dicts with keys
  title, link (video page URL), guid, pub_date (ISO 8601 with tz),
  video_url (direct mp4 URL), cover_url (optional), video_length (optional bytes)
Writes feed.xml next to this script.

Each item body contains only a playable <video> element (no caption text),
plus an <enclosure> and media:content so readers like Inoreader can play it inline.
"""
import json
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

BASE = Path(__file__).resolve().parent
FEED_URL = "https://2995496784.github.io/douyin-rss/feed.xml"
CHANNEL_TITLE = "抖音 - 珂姬与科技"
CHANNEL_LINK = (
    "https://www.douyin.com/user/"
    "MS4wLjABAAAAV9d7Sz2k0Dlln_reBA49M9c3qOM3O6oLJrTXtR44UTUxXNfYwQzBaaZbGnF6cMbG"
)
CHANNEL_DESC = "抖音账号「珂姬与科技」的视频更新，可在阅读器内直接播放。"


def item_xml(it: dict) -> str:
    title = escape(it["title"])
    link = escape(it["link"])
    guid = escape(it["guid"])
    pub = format_datetime(datetime.fromisoformat(it["pub_date"]))
    video_url = it["video_url"]
    cover = it.get("cover_url") or ""
    poster = f' poster={quoteattr(cover)}' if cover else ""
    length = int(it.get("video_length") or 0)
    body = (
        f'<video controls preload="metadata" playsinline{poster} '
        f'src={quoteattr(video_url)}></video>'
    )
    media_thumb = (
        f'\n      <media:thumbnail url={quoteattr(cover)} />' if cover else ""
    )
    return f"""    <item>
      <title>{title}</title>
      <link>{link}</link>
      <guid isPermaLink="false">{guid}</guid>
      <pubDate>{pub}</pubDate>
      <description>{escape(body)}</description>
      <content:encoded><![CDATA[{body}]]></content:encoded>
      <enclosure url={quoteattr(video_url)} length="{length}" type="video/mp4" />
      <media:content url={quoteattr(video_url)} type="video/mp4" medium="video" />{media_thumb}
    </item>"""


def main() -> None:
    items = json.loads((BASE / "items.json").read_text(encoding="utf-8"))
    items.sort(key=lambda x: x["pub_date"], reverse=True)
    now = format_datetime(datetime.now().astimezone())
    items_xml = "\n".join(item_xml(it) for it in items)
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
     xmlns:atom="http://www.w3.org/2005/Atom"
     xmlns:content="http://purl.org/rss/1.0/modules/content/"
     xmlns:media="http://search.yahoo.com/mrss/">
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
    print(f"wrote feed.xml with {len(items)} items")


if __name__ == "__main__":
    main()
