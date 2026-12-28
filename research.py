"""Morning topic research: opens a GitHub issue asking the channel owner what to make."""
import datetime as dt
import json
import os

import requests

import main
import trends

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def research():
    feed = trends.trending(main.UA, "hi")
    done = json.loads(main.HISTORY.read_text()) if main.HISTORY.exists() else []
    today = dt.datetime.now(IST).strftime("%d %B %Y")
    prompt = (
        f"Today is {today}. You research topics for a Hindi YouTube Shorts channel for Indian viewers. "
        f"TRENDING NOW:\n{chr(10).join(feed)}\n\n{main.SAFE} "
        "Suggest 14 topics Indians would love to watch today, best first. Mix: at least 3 video games or gaming "
        "(the owner likes topics such as GTA), 3 technology, 2 sports, 2 movies, shows or famous achievers, "
        "the rest anything hot. Prefer items in the feed or events in the next two weeks. Do not invent news. "
        "The video is a facts story written ONLY from the Wikipedia article, so each idea must be something that "
        "article can really deliver: no guides, how-to-find tips, rumours, prices or breaking details. The article "
        "must be about that exact subject, never just its parent company or a general word. "
        f"Skip these already made: {done[-200:]}. "
        'Return a JSON list of {"idea": str (short catchy English video idea), "why": str (max 12 words, '
        'simple English), "wiki": str (exact English Wikipedia article title)}. Use exactly these three keys.')
    for attempt in range(3):  # the backup model sometimes ignores the format
        ideas = main.ask(prompt)
        if isinstance(ideas, dict):
            ideas = next((v for v in ideas.values() if isinstance(v, list)), [])
        ideas = [x for x in ideas if isinstance(x, dict) and all(x.get(k) for k in ("idea", "why", "wiki"))]
        if len(ideas) >= 8:
            break
        print("Unexpected format, asking again", flush=True)
    good = []
    for x in ideas:
        try:
            if x["wiki"] not in done and len(main.wiki(x["wiki"])) >= 2000:
                good.append(x)
        except Exception as e:
            print("skipped", x, e, flush=True)
        if len(good) == 10:
            break
    if not good:
        raise RuntimeError("No usable topics found")
    return good


def clean(text):
    return " ".join(str(text).replace("[", "(").replace("]", ")").replace("@", "").split())


if __name__ == "__main__":
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    today = dt.datetime.now(IST).strftime("%d %b")
    lines = [f"{i}. **{clean(x['idea'])}**: {clean(x['why'])} [wiki: {x['wiki']}]"
             for i, x in enumerate(research(), 1)]
    body = (f"@{owner} which videos should I make today?\n\n" + "\n".join(lines) +
            "\n\n**Reply with a comment:**\n- `1 4` makes those videos as private, so you can watch them first\n"
            "- `1 4 public` makes and publishes them\n- `topic: GTA VI` for your own topic\n\n"
            "Pick up to 3 a day; the free voice has a daily limit.")
    api = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/issues"
    auth = {"Authorization": "Bearer " + os.environ["GH_TOKEN"]}
    r = requests.post(api, headers=auth, timeout=30,
                      json={"title": f"Today's video topics ({today})", "body": body, "labels": ["topics"]})
    r.raise_for_status()
    print(r.json()["html_url"])
    print(body)
