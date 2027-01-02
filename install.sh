#!/usr/bin/env bash
# One-click z0 miner buat GPU Linux baru.
# pakai: curl -fsSL https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main/install.sh | bash -s -- <z0w...|z01...> [rig]
set -euo pipefail
ACC="${1:-${Z0_WORKER_ID:-${Z0_ADDRESS:-}}}"
RIG="${2:-${Z0_WORKER:-rig1}}"
if [ -z "$ACC" ]; then echo "pakai: install.sh <z0w...|z01...> [rig]"; exit 1; fi
BASE="https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main"
if ! command -v python3 >/dev/null 2>&1; then
  apt-get update -y && apt-get install -y python3
fi
mkdir -p /root/z0
cd /root/z0
if command -v curl >/dev/null 2>&1; then
  curl -fsSL "$BASE/x.py" -o x.py
else
  python3 -c "import urllib.request;urllib.request.urlretrieve('$BASE/x.py','x.py')"
fi
python3 x.py setup
if [ -d /run/systemd/system ]; then
  cat >/etc/systemd/system/z0-miner.service <<EOF
[Unit]
Description=z0 miner
After=network-online.target
[Service]
WorkingDirectory=/root/z0
Environment=Z0_WORKER_ID=$ACC
Environment=Z0_WORKER=$RIG
ExecStart=/usr/bin/python3 /root/z0/x.py mine
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable --now z0-miner
  echo "jalan: systemctl status z0-miner   log: journalctl -u z0-miner -f"
else
  Z0_WORKER_ID="$ACC" Z0_WORKER="$RIG" nohup python3 x.py mine >> /root/z0/log-miner.txt 2>&1 &
  echo "jalan di background (tanpa systemd). log: tail -f /root/z0/log-miner.txt"
fi
