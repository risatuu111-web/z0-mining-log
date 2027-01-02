"""z0 mining manager: setup | mine | report | test. Stdlib only."""
import glob, hashlib, json, os, subprocess, sys, tarfile, time, urllib.request

VER = "1.0.0"
TARBALL = f"https://github.com/z0-Network/z0-Miner/releases/download/v{VER}/z0-miner-{VER}-linux-x86_64-cuda.tar.gz"
SHA = "af9fc442acb8935dd372831641bd6851b2af92e7ea511e5e26353940740f040f"
ROOT = os.path.dirname(os.path.abspath(__file__))
MINER_DIR = os.path.join(ROOT, "miner", f"z0-miner-{VER}-linux-x86_64-cuda")
MINER = os.path.join(MINER_DIR, "z0-miner")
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


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def setup():
    if os.path.isfile(MINER) and os.access(MINER, os.X_OK):
        print(f"miner siap: {MINER}")
        return
    os.makedirs(os.path.dirname(MINER_DIR), exist_ok=True)
    tgz = os.path.join(ROOT, "miner", os.path.basename(TARBALL))
    if not os.path.isfile(tgz) or sha256(tgz) != SHA:
        print("download miner linux cuda ...")
        req = urllib.request.Request(TARBALL, headers=UA)
        with urllib.request.urlopen(req, timeout=180) as r, open(tgz, "wb") as f:
            while chunk := r.read(1 << 20):
                f.write(chunk)
    got = sha256(tgz)
    if got != SHA:
        sys.exit(f"sha256 salah: {got}")
    with tarfile.open(tgz, "r:gz") as t:
        t.extractall(os.path.join(ROOT, "miner"))
    os.chmod(MINER, 0o755)
    print(f"miner siap: {MINER}")


def account_from_env():
    acc = os.environ.get("Z0_WORKER_ID") or os.environ.get("Z0_ADDRESS") or ""
    return acc.strip()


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
    cmd = a[0] if a else "test"
    if cmd == "setup":
        setup()
    elif cmd == "mine":
        mine()
    elif cmd == "report":
        w = a[a.index("--worker") + 1] if "--worker" in a else None
        loop = int(a[a.index("--loop") + 1]) if "--loop" in a else 0
        report(w, loop)
    elif cmd == "test":
        self_test()
    else:
        sys.exit("pakai: setup | mine | report | test")
