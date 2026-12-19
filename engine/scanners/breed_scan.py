"""BREED-SCAN — extra bounty-lijnen naast LB/Opire (x1000-net).
Bronnen: GitHub-issue-search (verse bounty-issues), stacker.news/jobs, cov.cc/jobs.
Output: bounties_breed.json + console-samenvatting.
"""
import json, re, time, urllib.request, urllib.parse, sys
from pathlib import Path

REWARD_RE = re.compile(r"\d[\d.,]{0,9}\s*(sats|sat\b|btc|\$|usd|eur|€)", re.I)
NEP_RE = re.compile(r"\[BOUNTY|bounty-plaza|bounty-bot|\$9\d\d", re.I)

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
import ghauth
UA = {"User-Agent": "swarm-breedscan"}

def get(url, timeout=25):
    hdrs = dict(UA)
    if "api.github.com" in url:
        hdrs.update(ghauth.headers())
    req = urllib.request.Request(url, headers=hdrs)
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")

def gh_search(q, label):
    url = "https://api.github.com/search/issues?q=" + urllib.parse.quote(q) + "&sort=created&order=desc&per_page=20"
    try:
        d = json.loads(get(url))
        out = []
        for it in d.get("items", []):
            parts = it["repository_url"].split("/")
            txt = it["title"] + " " + (it.get("body") or "")[:2000]
            reward = bool(REWARD_RE.search(txt))
            verlopen = False
            m = re.search(r"(deadline|decay|verloop)[^.\n]{0,60}?(20[0-2][0-9])", txt, re.I)
            if m and int(m.group(2)) < 2026:
                verlopen = True
            nep = bool(NEP_RE.search(txt)) or verlopen or (it["comments"] == 0 and it["created_at"][:10] >= "2026-12-01")
            out.append({"bron": "github:" + label, "repo": "/".join(parts[-2:]), "nr": it["number"],
                        "titel": it["title"][:100], "url": it["html_url"], "created": it["created_at"][:10],
                        "comments": it["comments"], "reward_signaal": reward, "quarantaine": nep, "verlopen": verlopen})
        return out
    except Exception as e:
        print("  github " + label + " fout:", str(e)[:70])
        return []

def stacker_jobs():
    try:
        h = get("https://stacker.news/jobs")
        links = re.findall(r'href="(/items/\d+[^"]*)"[^>]*>\s*([^<]{8,120})\s*<', h)
        return [{"bron": "stacker.news", "repo": "-", "nr": "-", "titel": t.strip()[:100],
                 "url": "https://stacker.news" + u, "created": "?", "comments": 0} for u, t in links[:15]]
    except Exception as e:
        print("  stacker fout:", str(e)[:70])
        return []

def cov_jobs():
    try:
        h = get("https://cov.cc/api/jobs")
        d = json.loads(h)
        items = d if isinstance(d, list) else d.get("jobs") or d.get("data") or []
        out = []
        for j in items[:15]:
            if isinstance(j, dict):
                out.append({"bron": "cov.cc", "repo": "-", "nr": "-", "titel": str(j.get("title") or j.get("name") or "")[:100],
                            "url": str(j.get("url") or j.get("link") or "https://cov.cc"), "created": "?", "comments": 0})
        return out
    except Exception as e:
        print("  cov fout:", str(e)[:70])
        return []

def run():
    alles = []
    queries = [
        ('"lightning bounty" state:open created:>2026-11-01', "lb-bounty"),
        ('"btc bounty" state:open created:>2026-11-01', "btc-bounty"),
        ('bounty in:title state:open created:>2026-12-01 bitcoin OR sats OR lightning', "verse"),
        ('"reward" in:title state:open created:>2026-12-01 sats', "reward-sats"),
    ]
    for q, lab in queries:
        r = gh_search(q, lab)
        print("  github " + lab + ": " + str(len(r)))
        alles += r
        time.sleep(7)  # rate-limit: 10 search/min onauthenticated
    sn = stacker_jobs();  print("  stacker.news: " + str(len(sn)));  alles += sn
    cv = cov_jobs();      print("  cov.cc: " + str(len(cv)));        alles += cv
    (BASE / "bounties_breed.json").write_text(json.dumps(alles, indent=1, ensure_ascii=False), encoding="utf-8")
    print("TOTAAL verse kandidaten: " + str(len(alles)) + " -> bounties_breed.json")
    for x in alles[:12]:
        print("  [" + x["bron"] + "] " + x["repo"] + "#" + str(x["nr"]) + " | " + x["titel"][:70])
    return alles

if __name__ == "__main__":
    run()
