"""CASH-POLL — on-chain saldi van de 3 adressen via mempool.space, 24/7."""
import json, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "status" / "cash.json"
ADRESSEN = {
    "3J37AEDGErrG7mttSfUerjyiZwRkEMu8Qr": "P2SH EUR-route",
    "bc1qpj5xmvafwraltwz6awhm0d99xerrz55vs20ul0": "bech32 BTC-bestemming",
    "bc1pp4z0vh34ct7vzpgru3x3ppctz8u57vef0ynrs3rtpyd0dsrkc6dsy69w9r": "WoS on-chain",
}


def saldo_sats(addr):
    url = "https://mempool.space/api/address/" + addr
    req = urllib.request.Request(url, headers={"User-Agent": "swarm-cashpoll"})
    with urllib.request.urlopen(req, timeout=25) as r:
        d = json.load(r)
    cs = d.get("chain_stats", {})
    return int(cs.get("funded_txo_sum", 0)) - int(cs.get("spent_txo_sum", 0))


def main():
    prev = {}
    if OUT.exists():
        try:
            prev = json.loads(OUT.read_text()).get("adressen", {})
        except Exception:
            prev = {}
    res, hits = {}, []
    for a, label in ADRESSEN.items():
        try:
            s = saldo_sats(a)
            res[a] = {"label": label, "sats": s}
            if s > 0 and int(prev.get(a, {}).get("sats", 0)) < s:
                hits.append({"adres": a, "label": label, "sats": s})
        except Exception as e:
            res[a] = {"label": label, "error": str(e)[:120]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"checked": int(time.time()), "adressen": res}, indent=2, ensure_ascii=False), encoding="utf-8")
    print("CASH-POLL:", json.dumps(res, ensure_ascii=False)[:400], "| nieuw-binnen:", len(hits))
    return hits


if __name__ == "__main__":
    main()
