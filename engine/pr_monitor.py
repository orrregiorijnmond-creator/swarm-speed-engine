"""PR-MONITOR — bewaakt de open swarm-PRs 24/7 (GitHub Actions).
Schrijft status/prs.json; detecteert merges + nieuwe comments."""
import json, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(BASE))
import ghauth

PRS = [
    ("PrimalHQ/primal-android-app", 1129, "LB #1055 — 50.000 sats"),
    ("PrimalHQ/primal-web-app", 258, "LB #133 — 50.000 sats"),
    ("PrimalHQ/primal-ios-app", 233, "LB #206 — 50.000 sats"),
    ("HiveForensics-AI/knolo-core", 1809, "Knolo #294 — $1.000-pool"),
]
OUT = ROOT / "status" / "prs.json"


def api(path):
    req = urllib.request.Request("https://api.github.com" + path, headers=ghauth.headers())
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.load(r)


def main():
    prev = {}
    if OUT.exists():
        try:
            prev = {p["repo"] + "#" + str(p["nr"]): p for p in json.loads(OUT.read_text())}
        except Exception:
            prev = {}
    out, merged, new_comments = [], [], []
    for repo, nr, why in PRS:
        try:
            pr = api("/repos/%s/pulls/%d" % (repo, nr))
            rec = {"repo": repo, "nr": nr, "why": why, "state": pr["state"],
                   "merged": bool(pr.get("merged")), "comments": pr["comments"],
                   "review_comments": pr["review_comments"], "updated": pr["updated_at"],
                   "checked": int(time.time())}
            old = prev.get(repo + "#" + str(nr))
            if rec["merged"]:
                merged.append(repo + "#" + str(nr))
            elif old and (rec["comments"] + rec["review_comments"]) > (old["comments"] + old["review_comments"]):
                new_comments.append(repo + "#" + str(nr))
            out.append(rec)
        except Exception as e:
            out.append({"repo": repo, "nr": nr, "why": why, "error": str(e)[:120], "checked": int(time.time())})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {"checked": int(time.time()),
               "open": sum(1 for r in out if r.get("state") == "open" and not r.get("error")),
               "merged": merged, "new_comments": new_comments}
    print("PR-MONITOR:", json.dumps(summary, ensure_ascii=False))
    return summary


if __name__ == "__main__":
    main()
