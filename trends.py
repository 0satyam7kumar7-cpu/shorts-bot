"""What people are searching and reading today (free public feeds)."""
import datetime as dt
import xml.etree.ElementTree as ET

import requests


def trending(headers):
    items = []
    try:
        r = requests.get("https://trends.google.com/trending/rss?geo=US", headers=headers, timeout=30)
        r.raise_for_status()
        for item in ET.fromstring(r.content).iter("item"):
            news = [e.text for e in item.iter() if e.tag.endswith("news_item_title") and e.text]
            items.append(f"search: {item.findtext('title')} ({'; '.join(news[:2])})")
    except Exception as e:
        print("Google Trends failed:", e, flush=True)
    try:
        day = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
        r = requests.get("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/"
                         f"{day:%Y/%m/%d}", headers=headers, timeout=30)
        r.raise_for_status()
        for a in r.json()["items"][0]["articles"][:60]:
            if ":" not in a["article"] and a["article"] != "Main_Page":
                items.append("wikipedia: " + a["article"].replace("_", " "))
    except Exception as e:
        print("Wikipedia trends failed:", e, flush=True)
    return items
