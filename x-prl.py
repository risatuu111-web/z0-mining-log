"""x-prl.py: miner Pearl (PRL) sekali jalan untuk GPU NVIDIA Linux (Clore dll). Stdlib only.

Miner: KRig v1.8.2 dari github.com/kryptex/krig-miner (0% dev fee di pool Kryptex), dicek SHA256.
Pool : Kryptex, stratum+ssl://prl.kryptex.network:8048. Fee pool 3% (PPS+) atau 1% (SOLO).

  python3 x-prl.py <prl1p...> [rig] [--solo] [--ganti-z0]   setup + jalan di background
  python3 x-prl.py mine                                      loop foreground (dipakai systemd)
  python3 x-prl.py status [--wallet prl1p...]                hashrate lokal + saldo di explorer
  python3 x-prl.py stop                                      hentikan miner PRL
  python3 x-prl.py test                                      cek format alamat dan argumen

Wallet harus alamat Pearl asli: prl1p + 58 karakter (total 63). Alamat 0x (EVM) tidak bisa.
"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, tarfile, time, urllib.request

VER = "1.8.2"
TARBALL = f"https://github.com/kryptex/krig-miner/releases/download/v{VER}/krig-miner-{VER}-linux-x64.tar.gz"
SHA = "7a104c3dba3a41b9787fc43413f0cedaae78dab4284ab856633821161634c01d"  # digest resmi dari GitHub release
POOL = "stratum+ssl://prl.kryptex.network:8048"
RAW = "https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main/x-prl.py"
ROOT = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else "/root/prl"
MDIR = os.path.join(ROOT, "miner-prl")
SELF = os.path.join(ROOT, "x-prl.py")
CONF = os.path.join(ROOT, "prl.json")          # alamat publik + rig + mode, tanpa secret
LOG = os.path.join(ROOT, "log-prl.txt")
UNIT = "/etc/systemd/system/prl-miner.service"
API_PORT = 12000
UA = {"User-Agent": "Mozilla/5.0"}
ADDR = re.compile(r"^prl1p[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{58}$")


def valid(addr):
    return bool(ADDR.match(addr or ""))


def user_arg(addr, rig, solo):
    """Format Kryptex: wallet/worker. SOLO: solo:wallet/worker."""
    return ("solo:" if solo else "") + f"{addr}/{rig}"


def miner_cmd(binary, addr, rig, solo):
    return [binary, "--url", POOL, "--user", user_arg(addr, rig, solo),
            "--api-port", str(API_PORT), "--api-host", "127.0.0.1", "--no-tui"]


def save_self():
    """Jalan lewat curl | python3 -: tidak ada file skrip, jadi simpan salinan dari GitHub untuk systemd."""
    os.makedirs(ROOT, exist_ok=True)
    here = os.path.abspath(__file__) if "__file__" in globals() else None
    if here and os.path.isfile(here):
        if here != os.path.abspath(SELF):
            shutil.copy(here, SELF)
        return
    with urllib.request.urlopen(urllib.request.Request(RAW, headers=UA), timeout=60) as r, open(SELF, "wb") as f:
        shutil.copyfileobj(r, f)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def find_binary():
    for p in glob.glob(os.path.join(MDIR, "**", "krig-miner"), recursive=True):
        if os.path.isfile(p):
            return p
    return None


def setup():
    b = find_binary()
    if b and os.access(b, os.X_OK):
        return b
    os.makedirs(MDIR, exist_ok=True)
    tgz = os.path.join(MDIR, os.path.basename(TARBALL))
    if not os.path.isfile(tgz) or sha256(tgz) != SHA:
        print(f"download KRig {VER} (~120 MB) ...", flush=True)
        with urllib.request.urlopen(urllib.request.Request(TARBALL, headers=UA), timeout=300) as r, open(tgz, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    got = sha256(tgz)
    if got != SHA:
        os.remove(tgz)
        sys.exit(f"SHA256 tidak cocok ({got}). File dihapus, miner tidak dijalankan.")
    print("SHA256 cocok dengan rilis resmi.", flush=True)
    with tarfile.open(tgz, "r:gz") as t:
        t.extractall(MDIR, filter="data") if sys.version_info >= (3, 12) else t.extractall(MDIR)
    b = find_binary()
    if not b:
        sys.exit("krig-miner tidak ditemukan di dalam arsip")
    os.chmod(b, 0o755)
    print(f"miner siap: {b}")
    return b


def z0_running():
    try:
        if subprocess.call(["systemctl", "is-active", "--quiet", "z0-miner"]) == 0:
            return "systemd"
    except FileNotFoundError:
        pass
    out = subprocess.run(["pgrep", "-f", "z0-miner"], capture_output=True, text=True).stdout.strip()
    return "proses" if out else ""


def stop_z0(kind):
    if kind == "systemd":
        subprocess.call(["systemctl", "disable", "--now", "z0-miner"])
    subprocess.call(["pkill", "-f", "x.py mine"])
    subprocess.call(["pkill", "-f", "z0-miner"])
    print("miner Z0 dihentikan (GPU dipakai PRL).")


def cuda_env():
    env = os.environ.copy()
    dirs = [p for p in ["/usr/local/cuda/lib64"] + sorted(glob.glob("/usr/local/cuda-*/lib64")) if os.path.isdir(p)]
    if dirs:
        env["LD_LIBRARY_PATH"] = ":".join(dirs) + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    return env


def start(addr, rig, solo, ganti_z0):
    if not valid(addr):
        sys.exit("alamat harus prl1p... (63 karakter). Alamat 0x/EVM tidak bisa menerima PRL.")
    kind = z0_running()
    if kind and not ganti_z0:
        sys.exit("miner Z0 masih jalan di GPU ini. Tambah --ganti-z0 kalau memang mau pindah ke PRL.")
    if kind:
        stop_z0(kind)
    save_self()
    with open(CONF, "w") as f:
        json.dump({"wallet": addr, "rig": rig, "solo": solo}, f)
    setup()
    if os.path.isdir("/run/systemd/system") and os.geteuid() == 0:
        with open(UNIT, "w") as f:
            f.write(f"[Unit]\nDescription=prl miner\nAfter=network-online.target\nWants=network-online.target\n"
                    f"[Service]\nWorkingDirectory={ROOT}\nExecStart=/usr/bin/env python3 {SELF} mine\n"
                    f"Restart=always\nRestartSec=10\n[Install]\nWantedBy=multi-user.target\n")
        subprocess.call(["systemctl", "daemon-reload"])
        subprocess.call(["systemctl", "enable", "--now", "prl-miner"])
        print("systemd prl-miner aktif. cek: journalctl -u prl-miner -f")
    else:
        log = open(LOG, "ab")
        p = subprocess.Popen(["python3", SELF, "mine"], cwd=ROOT, env=cuda_env(), stdout=log, stderr=log,
                             start_new_session=True)
        print(f"miner PRL jalan di background pid {p.pid}. log: tail -f {LOG}")
    print(f"mode {'SOLO (fee 1%)' if solo else 'pool PPS+ (fee 3%)'}, rig {rig}")
    print(f"halaman pool : https://pool.kryptex.com/prl/miner/stats/{addr}")
    print(f"explorer     : https://pearltrack.io/address/{addr}")


def mine():
    if not os.path.isfile(CONF):
        sys.exit("belum setup: jalankan x-prl.py <prl1p...> dulu")
    c = json.load(open(CONF))
    cmd = miner_cmd(setup(), c["wallet"], c["rig"], c["solo"])
    print("jalankan:", " ".join(cmd), flush=True)
    try:
        while True:
            rc = subprocess.call(cmd, cwd=os.path.dirname(cmd[0]), env=cuda_env())
            print(f"miner exit {rc}, restart 10 dtk ...", flush=True)
            time.sleep(10)
    except KeyboardInterrupt:
        print("stop")


def stop():
    if os.path.isfile(UNIT):
        subprocess.call(["systemctl", "disable", "--now", "prl-miner"])
    subprocess.call(["pkill", "-f", "x-prl.py mine"])
    subprocess.call(["pkill", "-f", "krig-miner"])
    print("miner PRL dihentikan.")


def status(addr=None):
    if not addr and os.path.isfile(CONF):
        addr = json.load(open(CONF))["wallet"]
    try:  # API lokal KRig (hanya 127.0.0.1)
        with urllib.request.urlopen(f"http://127.0.0.1:{API_PORT}/", timeout=5) as r:
            print("miner lokal:", r.read(1500).decode(errors="replace"))
    except Exception as e:  # noqa: BLE001
        print("miner lokal: tidak menjawab", e)
    if addr:
        try:
            req = urllib.request.Request(f"https://pearltrack.io/api/address/{addr}", headers=UA)
            a = json.load(urllib.request.urlopen(req, timeout=20))
            print(f"explorer: saldo {a['balanceGrains']/1e8:.4f} PRL, diterima {a['totalReceivedGrains']/1e8:.4f} PRL, "
                  f"{a['txCount']} transaksi")
        except Exception as e:  # noqa: BLE001
            print("explorer: alamat belum punya transaksi atau tidak terbaca", e)
        print(f"pool: https://pool.kryptex.com/prl/miner/stats/{addr}")


def self_test():
    a = "prl1puv0gqv4x0wd0ylwz086y3sqrg4a6umza9r08aecehjrmdqq7mctsmqaqsh"
    assert valid(a) and len(a) == 63
    assert not valid("0x55d398326f99059fF775485246999027B3197955")
    assert not valid("prl1q" + "q" * 58)
    assert user_arg(a, "rig1", False) == f"{a}/rig1"
    assert user_arg(a, "rig1", True) == f"solo:{a}/rig1"
    assert miner_cmd("/x/krig-miner", a, "r", False)[1:3] == ["--url", POOL]
    assert "--no-tui" in miner_cmd("/x/krig-miner", a, "r", False)
    print("ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    flags = {x for x in a if x.startswith("--")}
    pos = [x for x in a if not x.startswith("--") and (a.index(x) == 0 or a[a.index(x) - 1] != "--wallet")]
    cmd = a[0]
    if cmd == "mine":
        mine()
    elif cmd == "stop":
        stop()
    elif cmd == "status":
        status(a[a.index("--wallet") + 1] if "--wallet" in a else None)
    elif cmd == "test":
        self_test()
    else:
        start(pos[0], pos[1] if len(pos) > 1 else "rig1", "--solo" in flags, "--ganti-z0" in flags)
