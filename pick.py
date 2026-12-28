"""Turns the owner's reply on a topics issue into videos."""
import os
import re
import sys

import requests

import main

reply = os.environ["REPLY"].strip()
public = bool(re.search(r"\bpublic\b", reply, re.I))
rest = re.sub(r"\bpublic\b", "", reply, flags=re.I).strip()
listed = dict(re.findall(r"^(\d+)\. .*\[wiki: (.+)\]\s*$", os.environ["ISSUE"].replace("\r", ""), re.M))
topics = []
if re.fullmatch(r"[\d\s,&.]+", rest):
    topics = [listed[n] for n in re.findall(r"\d+", rest) if n in listed]
elif rest.lower().startswith("topic:"):
    r = requests.get("https://en.wikipedia.org/w/api.php", headers=main.UA, timeout=30, params={
        "action": "query", "list": "search", "srsearch": rest[6:].strip(), "srlimit": 1, "format": "json"})
    r.raise_for_status()
    topics = [x["title"] for x in r.json()["query"]["search"]]
if not topics:
    sys.exit("I did not understand the reply")
os.environ["TOPICS"] = "|".join(topics[:3])
os.environ["PRIVACY"] = "public" if public else "private"
os.execv(sys.executable, [sys.executable, "main.py"])
