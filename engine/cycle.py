"""CYCLE — licht swarm-wiel voor GitHub Actions (publieke repo = onbeperkt gratis).
scanners -> pr_monitor -> cash_poll -> status/*.json; bij CASH/MERGE/COMMENTS: issue-comment."""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
sys.path.insert(0, str(BASE))

SCANNERS = ["scanners/bounties.py", "scanners/breed_scan.py",
            "scanners/bounty_comments_scan.py", "scanners/opire_monitor.py"]


def run_scanner(rel, timeout=110):
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, rel], cwd=str(BASE), capture_output=True, text=True, timeout=timeout)
        return {"ok": r.returncode == 0, "secs": round(time.time() - t0, 1),
                "out": (r.stdout or "")[-600:], "err": (r.stderr or "")[-300:]}
    except subprocess.TimeoutExpired:
        return {"ok": False, "secs": round(time.time() - t0, 1), "error": "timeout"}


def _call(method, path, body=None):
    tok = os.environ.get("LB_GH_PAT") or os.environ.get("GITHUB_TOKEN")
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not tok or not repo:
        return {"error": "no token/repo"}
    h = {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json",
         "User-Agent": "swarm-cycle", "Content-Type": "application/json"}
    req = urllib.request.Request("https://api.github.com" + path, headers=h, method=method,
                                 data=json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.load(r)
    except Exception as e:
        return {"error": str(e)[:150]}


def issue_comment(text):
    found = _call("GET", "/repos/%s/issues?state=open&per_page=30" % os.environ.get("GITHUB_REPOSITORY", ""))
    num = None
    if isinstance(found, list):
        for it in found:
            if it["title"].startswith("SPEED FEED"):
                num = it["number"]
                break
    if num is None:
        d = _call("POST", "/repos/%s/issues" % os.environ["GITHUB_REPOSITORY"],
                  {"title": "SPEED FEED — live swarm-status", "body": "Live-feed; aangemaakt door cycle."})
        num = d.get("number")
    if num:
        _call("POST", "/repos/%s/issues/%s/comments" % (os.environ["GITHUB_REPOSITORY"], num), {"body": text})
    return num


def main():
    import pr_monitor, cash_poll
    scans = {}
    for rel in SCANNERS:
        scans[rel] = run_scanner(rel)
    prs = pr_monitor.main()
    cash_hits = cash_poll.main()
    latest = {"ts": int(time.time()),
              "iso": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + " UTC",
              "scans": {k: {"ok": v.get("ok"), "secs": v.get("secs"), "error": v.get("error")} for k, v in scans.items()},
              "prs": prs, "cash_hits": cash_hits}
    sd = ROOT / "status"
    sd.mkdir(exist_ok=True)
    (sd / "latest.json").write_text(json.dumps(latest, indent=2, ensure_ascii=False), encoding="utf-8")
    notable = []
    if cash_hits:
        notable.append("CASH BINNEN: " + json.dumps(cash_hits, ensure_ascii=False))
    if prs.get("merged"):
        notable.append("PR GEMERGED: " + ", ".join(prs["merged"]) + " -> direct claim+withdraw (S8_UITVOERKAART)!")
    if prs.get("new_comments"):
        notable.append("Nieuwe comments op PRs: " + ", ".join(prs["new_comments"]))
    if notable:
        issue_comment("\u26a1 " + time.strftime("%H:%M UTC") + "\n\n" + "\n".join("- " + n for n in notable))
    print("CYCLE DONE:", json.dumps({"prs": prs, "cash_hits": len(cash_hits), "notable": notable}, ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
