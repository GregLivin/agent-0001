# Raspberry Pi 5 deployment

The Pi hosts the Python runtime and local SQLite data. Keep the API bound to 127.0.0.1 until authentication and a secure remote-access method are configured.

## First run

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip git
git clone https://github.com/GregLivin/agent-0001.git
cd agent-0001
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m agent.main
```

The API listens on localhost port 8000 by default. Do not expose it directly to the public internet. A later milestone will add a dedicated service user, systemd unit, backups, and authenticated remote access.
