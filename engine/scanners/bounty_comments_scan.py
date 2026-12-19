"""BOUNTY-COMMENTS SCAN — ontdekkingslijn: "/bounty"-comments + prize-titels,
gepoort op reward/vertrouwen/merge-latentie. De "altijd nieuwe mogelijkheden"-motor (S9).
Bron: GitHub search (in:comments) —+vrij; merge-latentie = fast-lane-score (24u-cache)."""
import json, re, time, statistics, urllib.request, urllib.parse
from pathlib import Path
from datetime import datetime

import sys
BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
import ghauth
OUT = BASE / "bounties_comments.json"
CACHE = BASE / "merge_latency_cache.json"

REWARD_RE = re.compile(r"\d[\d.,]{0,9}\s*(sats|sat\b|btc|\$|usd|eur|€)", re.I)
NEP_RE = re.compile(r"\[BOUNTY|bounty-plaza|bounty-bot|\$9\d\d", re.I)


def gh(url):
    req = urllib.request.Request(url, headers=ghauth.headers())
    return json.loads(urllib.request.urlopen(req, timeout=25).read())


def merge_latency(repo):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    ent = cache.get(repo)
    if ent and time.time() - ent.get("ts", 0) < 86400:
        return ent.get("median_h")
    med = None
    try:
        pulls = gh("https://api.github.com/repos/" + repo + "/pulls?state=closed&sort=updated&direction=desc&per_page=15")
        lat = []
        for p in pulls:
            if p.get("merged_at") and p.get("created_at"):
                c = datetime.fromisoformat(p["created_at"].replace("Z", "+00:00"))
                m = datetime.fromisoformat(p["merged_at"].replace("Z", "+00:00"))
                lat.append((m - c).total_seconds() / 3600)
        med = round(statistics.median(lat), 1) if lat else None
    except Exception:
        pass
    cache[repo] = {"median_h": med, "ts": time.time()}
    CACHE.write_text(json.dumps(cache, indent=1))
    return med


def search(q, per_page=30):
    url = "https://api.github.com/search/issues?q=" + urllib.parse.quote(q) + "&sort=updated&order=desc&per_page=" + str(per_page)
    return gh(url).get("items", [])


def scan():
    items = []
    for q in ['"/bounty" in:comments created:>2026-12-10 state:open',
              'bounty in:title state:open created:>2026-12-01']:
        try:
            items += search(q)
        except Exception as e:
            print("search ERR:", str(e)[:80])
        time.sleep(7)
    seen, out = set(), []
    for it in items:
        repo = "/".join(it["repository_url"].split("/")[-2:])
        key = repo + "#" + str(it["number"])
        if key in seen:
            continue
        seen.add(key)
        txt = it["title"] + " " + (it.get("body") or "")[:1500]
        lat = merge_latency(repo)
        out.append({"repo": repo, "nr": it["number"], "titel": it["title"][:90], "url": it["html_url"],
                    "created": it["created_at"][:10], "comments": it["comments"],
                    "reward_signaal": bool(REWARD_RE.search(txt)), "nep": bool(NEP_RE.search(txt)),
                    "merge_mediaan_h": lat, "fast_lane": lat is not None and lat <= 48})
    out.sort(key=lambda x: (not (x["reward_signaal"] and not x["nep"]), not x["fast_lane"], -x["comments"]))
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    good = [x for x in out if x["reward_signaal"] and not x["nep"]]
    print("scan:", len(out), "kandidaten | reward-signaal (schoon):", len(good),
          "| fast-lane:", len([x for x in good if x["fast_lane"]]))
    for x in good[:12]:
        print("  -", x["repo"] + "#" + str(x["nr"]), "|", x["titel"][:55],
              "| merge:", x["merge_mediaan_h"], "u | comments:", x["comments"])
    return out


if __name__ == "__main__":
    scan()
