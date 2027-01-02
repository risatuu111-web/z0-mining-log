"""z0 one-shot miner manager (stdlib only).
Satu perintah: curl -fsSL <raw x.py> | python3 - <z0w...|z01...> [rig]
Command: (kosong)/start = setup+systemd sekali jalan | mine = foreground loop | report | test.
"""
import glob, hashlib, json, os, shutil, subprocess, sys, tarfile, time, urllib.request

VER = "1.0.0"
TARBALL = f"https://github.com/z0-Network/z0-Miner/releases/download/v{VER}/z0-miner-{VER}-linux-x86_64-cuda.tar.gz"
SHA = "af9fc442acb8935dd372831641bd6851b2af92e7ea511e5e26353940740f040f"
RAW_X = "https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main/x.py"
ROOT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "/root/z0"
MINER_DIR = os.path.join(ROOT, "miner", f"z0-miner-{VER}-linux-x86_64-cuda")
MINER = os.path.join(MINER_DIR, "z0-miner")
SELF = os.path.join(ROOT, "x.py")
UNIT = "/etc/systemd/system/z0-miner.service"
POOL_API = "https://pool.z0.network/api"
UA = {"User-Agent": "Mozilla/5.0"}


def miner_args(account, rig="rig1"):
    if account.startswith("z0w"):
        return ["--account", account if "." in account else f"{account}.{rig}"]
    return ["--address", account, "--rig", rig]


def cuda_env():
    env = os.environ.copy()
    dirs = [p for p in ["/usr/local/cuda/lib64", "/usr/local/cuda/targets/x86_64-linux/lib"]
            + sorted(glob.glob("/usr/local/cuda-*/targets/x86_64-linux/lib"))
            + sorted(glob.glob("/usr/local/cuda-*/lib64")) if os.path.isdir(p)]
    if dirs:
        old = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = ":".join(dirs) + (":" + old if old else "")
    return env


def _spin(label, enable=True):
    """Return (tick, done) callbacks for a tiny tty spinner on stderr."""
    if not enable or not sys.stderr.isatty():
        return (lambda *a: None), (lambda *a: None)
    frames = "|/-\\"
    state = {"i": 0}

    def tick(msg=None):
        state["i"] = (state["i"] + 1) % len(frames)
        sys.stderr.write(f"\r{frames[state['i']]} {msg or label} ")
        sys.stderr.flush()

    def done(msg=""):
        sys.stderr.write("\r" + " " * (len(label) + 4) + "\r" + (msg + "\n" if msg else ""))
        sys.stderr.flush()

    return tick, done


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def save_self():
    os.makedirs(ROOT, exist_ok=True)
    if os.path.abspath(__file__) != os.path.abspath(SELF) or not os.path.isfile(SELF):
        with urllib.request.urlopen(urllib.request.Request(RAW_X, headers=UA), timeout=60) as r, open(SELF, "wb") as f:
            shutil.copyfileobj(r, f)


def setup():
    if os.path.isfile(MINER) and os.access(MINER, os.X_OK):
        print(f"miner siap: {MINER}")
        return
    os.makedirs(os.path.dirname(MINER_DIR), exist_ok=True)
    tgz = os.path.join(ROOT, "miner", os.path.basename(TARBALL))
    if not os.path.isfile(tgz) or sha256(tgz) != SHA:
        print("download miner linux cuda ...", flush=True)
        tick, done = _spin("download miner")
        req = urllib.request.Request(TARBALL, headers=UA)
        with urllib.request.urlopen(req, timeout=180) as r, open(tgz, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            got = 0
            while chunk := r.read(1 << 20):
                f.write(chunk)
                got += len(chunk)
                tick(f"download miner {got/1048576:.1f}/{total/1048576:.1f} MB" if total else None)
        done("download selesai")
    got = sha256(tgz)
    if got != SHA:
        sys.exit(f"sha256 salah: {got}")
    with tarfile.open(tgz, "r:gz") as t:
        t.extractall(os.path.join(ROOT, "miner"))
    os.chmod(MINER, 0o755)
    print(f"miner siap: {MINER}")


def account_from_env():
    return (os.environ.get("Z0_WORKER_ID") or os.environ.get("Z0_ADDRESS") or "").strip()


def write_unit(acc, rig):
    return f"""[Unit]
Description=z0 miner
After=network-online.target
Wants=network-online.target
[Service]
WorkingDirectory={ROOT}
Environment=Z0_WORKER_ID={acc}
Environment=Z0_WORKER={rig}
ExecStart=/usr/bin/env python3 {SELF} mine
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
"""


def start(acc, rig):
    if not acc:
        sys.exit("pakai: x.py <z0w...|z01...> [rig]")
    save_self()
    setup()
    if os.path.isdir("/run/systemd/system") and os.geteuid() == 0:
        with open(UNIT, "w") as f:
            f.write(write_unit(acc, rig))
        subprocess.call(["systemctl", "daemon-reload"])
        subprocess.call(["systemctl", "enable", "--now", "z0-miner"])
        print("systemd z0-miner aktif. cek: systemctl status z0-miner | journalctl -u z0-miner -f")
        return
    env = cuda_env()
    env["Z0_WORKER_ID"] = acc
    env["Z0_WORKER"] = rig
    log = open(os.path.join(ROOT, "log-miner.txt"), "ab")
    p = subprocess.Popen(["python3", SELF, "mine"], cwd=ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
    print(f"miner jalan di background pid {p.pid}. log: {os.path.join(ROOT, 'log-miner.txt')}")


def mine():
    acc = account_from_env()
    if not acc:
        sys.exit("set Z0_WORKER_ID=z0w... (atau Z0_ADDRESS=z01...) dulu")
    setup()
    rig = os.environ.get("Z0_WORKER") or "rig1"
    cmd = [MINER] + miner_args(acc, rig)
    env = cuda_env()
    print("jalankan:", " ".join(cmd), flush=True)
    try:
        while True:
            rc = subprocess.call(cmd, cwd=MINER_DIR, env=env)
            print(f"miner exit {rc}, restart 5s ...", flush=True)
            time.sleep(5)
    except KeyboardInterrupt:
        print("stop")


def report(worker, loop=0):
    worker = (worker or os.environ.get("Z0_WORKER_ID") or "").split(".")[0]
    if not worker:
        sys.exit("kasih --worker z0w... atau set Z0_WORKER_ID")
    try:
        with open(os.path.join(ROOT, "log-saldo.txt"), "a", encoding="utf-8") as f:
            while True:
                req = urllib.request.Request(f"{POOL_API}/miner/{worker}", headers=UA)
                m = json.load(urllib.request.urlopen(req, timeout=30))
                b = m["balance"]
                line = (f"{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())} "
                        f"immature={b['immature']/1e8:.8f} Z0 "
                        f"confirmed={sum(c['amount'] for c in m['credits'] if c['state']=='confirmed')/1e8:.8f} "
                        f"paid={b['paid']/1e8:.8f} credits={len(m['credits'])}")
                print(line, flush=True)
                f.write(line + "\n")
                if not loop:
                    return
                time.sleep(loop)
    except KeyboardInterrupt:
        pass


def self_test():
    assert miner_args("z0wabc") == ["--account", "z0wabc.rig1"]
    assert miner_args("z0wabc.rig1") == ["--account", "z0wabc.rig1"]
    assert miner_args("z01xyz", "r2") == ["--address", "z01xyz", "--rig", "r2"]
    print("ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit("pakai: x.py <z0w...|z01...> [rig] | mine | report | test")
    cmd = a[0]
    if cmd == "start":
        start(a[1] if len(a) > 1 else "", a[2] if len(a) > 2 else "rig1")
    elif cmd == "mine":
        mine()
    elif cmd == "report":
        w = a[a.index("--worker") + 1] if "--worker" in a else None
        loop = int(a[a.index("--loop") + 1]) if "--loop" in a else 0
        report(w, loop)
    elif cmd == "test":
        self_test()
    else:
        start(cmd, a[1] if len(a) > 1 else "rig1")
