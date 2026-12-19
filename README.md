# swarm-speed-engine

Lichtgewicht 24/7-snelheidslaag voor het swarm-wiel, draaiend op **gratis GitHub-Actions-runners**
(publieke repo = onbeperkt gratis minuten).

- **Iedere 5 min** (cron) of handmatig (workflow_dispatch): bounty-scanners + PR-monitor + cash-poll.
- Resultaten -> `status/*.json` (wordt gecommit).
- **CASH binnen / PR gemerged / nieuwe comments** -> comment op het "SPEED FEED"-issue.
- Zonder secrets in de code: uses `GITHUB_TOKEN`.

Lokaal (deze PC) draait het volledige wiel (`run.py --loop`); deze repo is de snelle externe spare.
Zie `oracle/README.md` voor de zware optie: gratis Oracle-ARM-VM (4 cores/24GB, altijd gratis).
