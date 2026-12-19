"""Bounty-scanner LightningBounties: server-side rendered feed -> gestructureerd."""
import urllib.request, re, json, html as ht, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ghauth

URL = "https://app.lightningbounties.com/"
OUT = Path("bounties.json")
CACHE = Path("bounties_state_cache.json")
MAX_CHECK = 5000   # alleen bounties >= dit bedrag verifiëren (rate-limit bewaken)

def fetch_html():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (swarm-research)"})
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")

def parse(html):
    out = []
    for card in re.split(r'FeedCard_card__', html)[1:]:
        gh = re.search(r'href="(https://github\.com/[^"]+)"', card)
        title = re.search(r'FeedCard_title__\w+[^>]*>(.*?)</h3>', card, re.S)
        reward = re.search(r'SATPrice_value__\w+[^>]*>([\d,]+)</article>', card)
        date = re.search(r'opacity50[^>]*>((?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}[^<]*)</article>', card)
        if not (gh and title and reward):
            continue
        out.append({
            "repo_issue": gh.group(1),
            "titel": ht.unescape(re.sub(r"<[^>]+>", "", title.group(1))).strip(),
            "reward_sats": int(reward.group(1).replace(",", "")),
            "geplaatst": date.group(1).strip() if date else "?",
        })
    out.sort(key=lambda b: -b["reward_sats"])
    return out

def _cache():
    if CACHE.exists():
        try:
            return json.loads(CACHE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def gh_state(url):
    m = re.search(r"github\.com/([^/]+/[^/]+)/issues/(\d+)", url)
    if not m:
        return None
    req = urllib.request.Request(
        "https://api.github.com/repos/" + m.group(1) + "/issues/" + m.group(2),
        headers=ghauth.headers())
    try:
        return json.loads(urllib.request.urlopen(req, timeout=20).read()).get("state")
    except Exception:
        return None


def verifieer(bounties):
    """Levende-poort: issue-state checken (24u-cache) — LES 2026-12-18: 532k-lijst was verouderd (alles closed)."""
    import time
    cache = _cache()
    now = time.time()
    for b in bounties:
        if b["reward_sats"] < MAX_CHECK:
            b["live"] = None
            continue
        ent = cache.get(b["repo_issue"])
        if not ent or now - ent.get("ts", 0) > 86400:
            ent = {"state": gh_state(b["repo_issue"]), "ts": now}
            cache[b["repo_issue"]] = ent
        b["issue_state"] = ent["state"]
        b["live"] = (ent["state"] == "open") if ent["state"] else None
    CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False), encoding="utf-8")
    return bounties


def scan():
    b = verifieer(parse(fetch_html()))
    OUT.write_text(json.dumps(b, indent=2, ensure_ascii=False), encoding="utf-8")
    return b

if __name__ == "__main__":
    for x in scan():
        print(f"{x['reward_sats']:>8} sats | {x['geplaatst'][:16]} | {x['titel'][:60]} | {x['repo_issue']}")
