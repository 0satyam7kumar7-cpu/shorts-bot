"""What people are searching and reading today (free public feeds)."""
import datetime as dt
import os
import xml.etree.ElementTree as ET

import requests


def trending(headers, lang):
    region = "IN" if lang == "hi" else "US"
    items = []
    try:
        r = requests.get(f"https://trends.google.com/trending/rss?geo={region}", headers=headers, timeout=30)
        r.raise_for_status()
        for item in ET.fromstring(r.content).iter("item"):
            news = [e.text for e in item.iter() if e.tag.endswith("news_item_title") and e.text]
            items.append(f"search: {item.findtext('title')} ({'; '.join(news[:2])})")
    except Exception as e:
        print("Google Trends failed:", e, flush=True)
    try:
        day = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
        r = requests.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top/{lang}.wikipedia/all-access/"
                         f"{day:%Y/%m/%d}", headers=headers, timeout=30)
        r.raise_for_status()
        for a in r.json()["items"][0]["articles"][:60]:
            if ":" not in a["article"] and a["article"] != "Main_Page":
                items.append("wikipedia: " + a["article"].replace("_", " "))
    except Exception as e:
        print("Wikipedia trends failed:", e, flush=True)
    try:  # what is being discussed in technology
        r = requests.get("https://news.google.com/rss/headlines/section/topic/TECHNOLOGY"
                         f"?hl=en-{region}&gl={region}&ceid={region}:en", headers=headers, timeout=30)
        r.raise_for_status()
        items += ["tech news: " + i.findtext("title") for i in list(ET.fromstring(r.content).iter("item"))[:25]]
    except Exception as e:
        print("Tech news failed:", e, flush=True)
    print("Trend items:", {k: sum(x.startswith(k + ":") for x in items)
                           for k in ("search", "wikipedia", "tech news")}, flush=True)
    key = os.getenv("YT_API_KEY")  # optional: popular Indian Shorts from the last 3 days
    if key:
        try:
            since = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=3)
            r = requests.get("https://www.googleapis.com/youtube/v3/search", timeout=30, params={
                "key": key, "part": "snippet", "q": "funny hindi #shorts" if lang == "hi" else "funny facts quiz #shorts", "type": "video",
                "videoDuration": "short", "order": "viewCount", "regionCode": region, "relevanceLanguage": lang,
                "publishedAfter": since.strftime("%Y-%m-%dT%H:%M:%SZ"), "maxResults": 25})
            r.raise_for_status()
            items += ["youtube: " + x["snippet"]["title"] for x in r.json()["items"]]
        except Exception as e:  # never print the URL: it contains the key
            print("YouTube trends failed:", type(e).__name__, flush=True)
    return items
