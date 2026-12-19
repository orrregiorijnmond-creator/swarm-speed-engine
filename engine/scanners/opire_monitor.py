"""OPIRE-MONITOR — bewaakt op /reward-deposits en verse bounties. 100% autonoom (GitHub API).
Watchlist: MisakaNet-bounty 6787 + de 3 questions. Plus: search op NEW "[Bounty]" issues (7 dagen).
Nieuwe deposit => VAK + ALERT-record in MEMBRA. State in opire_state.json (alleen alerts op NIEUWS).
"""
import json, re, time, datetime, urllib.request, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))
import ghauth
STATE = BASE / "opire_state.json"
WATCH = ["Ikalus1988/MisakaNet"]
WATCH_ISSUES = ["6787", "5384", "5794", "6253"]

def gh(url):
    req = urllib.request.Request(url, headers=ghauth.headers())
    return json.loads(urllib.request.urlopen(req, timeout=20).read())

def laad_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"seen_rewards": [], "seen_bounties": []}

def sla_state(s):
    STATE.write_text(json.dumps(s, indent=2, ensure_ascii=False), encoding="utf-8")

def check_rewards(state):
    nieuw = []
    for num in WATCH_ISSUES:
        try:
            coms = gh("https://api.github.com/repos/" + WATCH[0] + "/issues/" + num + "/comments?per_page=100")
        except Exception as e:
            print("  watch", num, "fout:", str(e)[:60]); continue
        for c in coms:
            for m in re.finditer(r"/reward\s+(\d+)", c.get("body") or ""):
                key = num + ":" + c["id"].__str__() + ":" + m.group(1)
                if key not in state["seen_rewards"]:
                    nieuw.append({"issue": num, "user": c["user"]["login"], "bedrag": int(m.group(1)), "key": key})
                    state["seen_rewards"].append(key)
    return nieuw

def check_nieuwe_bounties(state):
    sinds = (datetime.datetime.utcnow() - datetime.timedelta(days=7)).strftime("%Y-%m-%d")
    try:
        d = gh("https://api.github.com/search/issues?q=repo:" + WATCH[0] + "+bounty+in:title+created:>" + sinds + "&sort=created&order=desc&per_page=10")
    except Exception as e:
        print("  search fout:", str(e)[:60]); return []
    nieuw = []
    for it in d.get("items", []):
        if str(it["number"]) not in state["seen_bounties"]:
            nieuw.append({"nummer": it["number"], "titel": it["title"][:80], "url": it["html_url"], "created": it["created_at"][:10]})
            state["seen_bounties"].append(str(it["number"]))
    return nieuw

def run():
    state = laad_state()
    rewards = check_rewards(state)
    bounties = check_nieuwe_bounties(state)
    sla_state(state)
    print("OPIRE-MONITOR:", time.strftime("%H:%M"), "| nieuwe /reward-deposits:", len(rewards), "| nieuwe bounty-issues:", len(bounties))
    for r in rewards:
        print("  REWARD:", r)
    for b in bounties:
        print("  NIEUW:", b["titel"], b["url"])
    try:
        import sys as _s
        _s.path.insert(0, str(BASE))
        import geheugen as g
        if rewards:
            g.onthouden("VAK", 5, "S9-Research", "opire,alert", "NIEUWE /reward-deposits: " + json.dumps(rewards, ensure_ascii=False), "alert")
        if bounties:
            g.onthouden("VAK", 4, "S9-Research", "opire,nieuw", "Nieuwe bounty-issues: " + json.dumps(bounties, ensure_ascii=False), "nieuws")
    except Exception:
        pass
    return rewards, bounties

if __name__ == "__main__":
    run()
