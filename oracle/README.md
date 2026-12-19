# Optie zwaar: Oracle Cloud Always Free (gratis server, altijd)

1. Aanmelden op https://signup.oracle.com (free tier; creditcard-verificatie, geen kosten binnen Always Free-limieten).
2. Compute -> Instances -> Create instance:
   - Image: Ubuntu 24.04 (or later)
   - Shape: **VM.Standard.A1.Flex** (Ampere ARM) — Always Free: tot 4 OCPU + 24 GB RAM
3. SSH naar de VM en één keer uitvoeren:

```bash
sudo apt update && sudo apt install -y python3 git
git clone https://github.com/orrregiorijnmond-creator/swarm-speed-engine.git
cd swarm-speed-engine
# continue swarm-cyclus elke 5 min:
while true; do python3 engine/cycle.py; sleep 300; done
```

Wil je dat GitHub-Actions-jobs op deze VM draaien (self-hosted runner, nog sneller/sterker):
GitHub -> Settings -> Actions -> Runners -> New self-hosted runner, en het getoonde
`config.sh`-commando op de VM uitvoeren.
