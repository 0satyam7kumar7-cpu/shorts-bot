#!/bin/sh
# Save the used-topic list, even when another run saved its own in the meantime.
git config user.name bot
git config user.email bot@users.noreply.github.com
cp history.json /tmp/history.mine
cp daily.json /tmp/daily.mine 2>/dev/null
for attempt in 1 2 3 4 5; do
  git fetch -q origin main && git reset -q --hard origin/main || exit 1
  python3 - <<'PY'
import json, os
old = json.load(open("history.json"))
new = [x for x in json.load(open("/tmp/history.mine")) if x not in old]
json.dump(old + new, open("history.json", "w"), indent=1)
if os.path.exists("/tmp/daily.mine"):
    mine = json.load(open("/tmp/daily.mine"))
    theirs = json.load(open("daily.json")) if os.path.exists("daily.json") else {}
    day = max(mine, default="")
    if day:
        json.dump({day: max(mine[day], theirs.get(day, 0))}, open("daily.json", "w"))
PY
  git add history.json
  [ -f daily.json ] && git add daily.json
  git diff --cached --quiet && exit 0
  git commit -qm "Add topic" && git push -q origin HEAD:main && exit 0
  sleep 10
done
exit 1
