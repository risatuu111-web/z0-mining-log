"""Laporan harian anak SD - mancing & belanja alat sekolah.
Data resmi tetap dari pool Z0 (aturan Z0 tidak diubah), bahasa laporan: memancing.
Jalan di laptop (baca log-live.txt) atau di GitHub Actions (baca API pool).
Update tiap 5 menit -> log-laporan.txt -> push GitHub."""
import os, subprocess, sys, time, json, urllib.request, random, csv
sys.stdout.reconfigure(encoding="utf-8")

DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(DIR, "log-live.txt")
LAPORAN = os.path.join(DIR, "log-laporan.txt")
SALDO_CSV = os.path.join(DIR, "catatan-saldo.csv")
WORKER = "z0wcevqb1f58jm1"
INTERVAL = 300  # 5 menit
NAMA_PANCINGAN = "Pancing-01"   # nama cerita untuk worker rig1

IKAN = ["Ikan Mas", "Ikan Nila", "Ikan Lele", "Ikan Gurame", "Ikan Patin",
        "Ikan Mujair", "Ikan Bawal", "Udang", "Ikan Gabus", "Ikan Sepat"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=20))

def angka(x, dec=2):
    """Format Indonesia: 1.234,56"""
    s = f"{x:,.{dec}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")

def bulat(x):
    return f"{x:,}".replace(",", ".")

def jam(t):
    return time.strftime("%H:%M:%S", time.gmtime(t + 7 * 3600)) if t else "-"

def baca_log_laptop():
    """Ambil baris hashrate terakhir dari log-live.txt (kalau ada)."""
    avg_kh, up, sh = 0.0, 0, "?"
    if os.path.exists(LOG):
        for ln in reversed(open(LOG, encoding="utf-8", errors="replace").readlines()[-40:]):
            if "H/s" in ln and "avg" in ln:
                try:
                    a = ln.split("avg ")[1].split(",")[0]
                    up = int(ln.split("up ")[1].split("s)")[0])
                    raw = ln.split("shares sent ")[1].split(" |")[0]  # "19 ok 19 bad 0"
                    p = raw.split()
                    sh = f"{p[0]} tangkapan, {p[4]} lepas"
                    avg_kh = float(a.split()[0]) * (1000 if "MH/s" in a else 1)
                except Exception:
                    pass
                break
    return avg_kh, up, sh

def data_z0():
    """Logika Z0 asli (tidak diubah): hashrate, share, saldo, network, estimasi."""
    avg_kh, up, sh = baca_log_laptop()
    w, st = {}, {}
    potong = []
    saldo_atoms = 0
    harian_nyata = 0.0
    try:
        w = get(f"https://pool.z0.network/api/miner/{WORKER}")
        b = w["balance"]
        saldo_atoms = b["paid"] + b["payable"] + b["immature"] + (b["immature_next"] or 0)
        rig = (w.get("rigs") or [{}])[0]
        if not avg_kh and rig.get("hashrate"):
            avg_kh = rig["hashrate"] / 1000.0   # H/s -> KH/s
        if rig.get("shares") is not None and (sh == "?" or rig["shares"] > int(sh.split()[0])):
            sh = f"{rig['shares']} tangkapan, 0 lepas"
        if rig.get("last_share"):
            potong.append(f"terakhir mancing jam {jam(rig['last_share'])}")
        kredit = w.get("credits") or []
        if len(kredit) >= 2:
            t0 = min(x["time"] for x in kredit)
            t1 = max(x["time"] for x in kredit)
            span_hari = max((t1 - t0) / 86400.0, 1e-9)
            total_z0 = sum(x["amount"] for x in kredit) / 1e8
            harian_nyata = total_z0 / span_hari
            potong.append(f"catatan {len(kredit)} tangkapan = {angka(total_z0, 8)} gantang selama {angka(span_hari, 3)} hari")
    except Exception:
        pass
    try:
        st = get("https://pool.z0.network/api/stats")
        net = next(l for l in st["lanes"] if l["algo"] == "qpow")["hashrate"] / 1e9
    except Exception:
        net = 21.0
    emisi = 2522.8  # aturan Z0: 962 blok/hari x reward ~13.11 x 20% lane
    z0_day = avg_kh / 1e6 / net * emisi if avg_kh else 0.0
    return avg_kh, up, sh, saldo_atoms / 1e8, net, emisi, z0_day, harian_nyata, potong, w, st

def rupiah(n):
    return "Rp " + angka(n, 0)

def rincian(w, st, saldo):
    """Bagian detail dari data pool (semua nyata)."""
    L = []
    b = w.get("balance") or {}
    rig = (w.get("rigs") or [{}])[0]
    kredit = w.get("credits") or []
    lane = next((l for l in (st.get("lanes") or []) if l.get("algo") == "qpow"), {})
    pay = st.get("payouts") or {}
    blk = lane.get("blocks") or {}
    z0 = st.get("z0") or {}
    tot = st.get("totals") or {}

    L.append("--- RINCIAN EMBER ADI (saldo di kolak) ---")
    L.append(f"Total di ember     : {angka(saldo, 8)} gantang ({bulat(int(round(saldo*1e8)))} atom; 1 gantang = 100.000.000 atom)")
    L.append(f"Sudah matang (paid): {angka(b.get('paid',0)/1e8, 8)} gantang")
    L.append(f"Bisa diambil (payable): {angka(b.get('payable',0)/1e8, 8)} gantang")
    L.append(f"Sedang ditimbang (immature): {angka(b.get('immature',0)/1e8, 8)} gantang")
    L.append(f"Giliran berikut (immature_next): {angka((b.get('immature_next') or 0)/1e8, 8)} gantang")
    L.append(f"Masih di dalam blok (in_block): {'ya' if b.get('in_block') else 'tidak'} | di jalan (in_flight): {b.get('in_flight', 0)}")
    min_ambil = b.get("min_payout_atoms", 100000000) / 1e8
    L.append(f"Minimal ambil      : {angka(min_ambil, 8)} gantang ({bulat(b.get('min_payout_atoms', 0))} atom)")
    kurang = max(0.0, min_ambil - saldo)
    L.append(f"Kurang untuk ambil : {angka(kurang, 8)} gantang")
    L.append("")

    L.append("--- RINCIAN TANGKAPAN (catatan kolak / credits) ---")
    if kredit:
        for i, x in enumerate(kredit, 1):
            L.append(f"{i}. blok {x.get('height')} | jam {jam(x.get('time'))} | {bulat(x.get('amount',0))} atom = {angka(x.get('amount',0)/1e8, 8)} gantang | {x.get('state')}")
        L.append(f"Total {len(kredit)} tangkapan = {bulat(sum(x.get('amount',0) for x in kredit))} atom = {angka(sum(x.get('amount',0) for x in kredit)/1e8, 8)} gantang")
    else:
        L.append("Belum ada catatan tangkapan.")
    L.append("")

    L.append("--- RINCIAN PANCINGAN ADI (rig) ---")
    L.append(f"Nama pancingan    : {NAMA_PANCINGAN} ({rig.get('rig', '-')})")
    L.append(f"Kekuatan sekarang : {angka(rig.get('hashrate',0)/1000.0, 2)} ribu tarikan/detik")
    L.append(f"Kekuatan 1 jam    : {angka(rig.get('hashrate_1h',0)/1000.0, 2)} ribu tarikan/detik")
    L.append(f"Tangkapan total   : {bulat(rig.get('shares',0))} | 10 menit terakhir: {bulat(rig.get('shares_10m',0))}")
    L.append(f"Terakhir mancing  : jam {jam(rig.get('last_share',0))}")
    L.append("")

    L.append("--- RINCIAN KOLAK (pool QPoW) ---")
    L.append(f"Algo              : {lane.get('algo','qpow')} | protokol {lane.get('protocol','z0-pool/1 (QUIC, UDP)')} | port {lane.get('port',7777)}")
    L.append(f"Kekuatan air kolak: {bulat(int(lane.get('hashrate',0)))} tarikan/detik ({angka(lane.get('hashrate',0)/1e9, 2)} miliar)")
    L.append(f"Pemancing aktif   : {bulat(lane.get('miners',0))} | pekerja: {bulat(lane.get('workers',0))} | tangkapan 10 menit: {bulat(lane.get('shares_10m',0))}")
    L.append(f"Blok kolak        : kandidat {bulat(blk.get('candidate',0))} | konfirmasi {bulat(blk.get('confirmed',0))} | matang {bulat(blk.get('matured',0))} | yatim {bulat(blk.get('orphaned',0))}")
    L.append(f"Biaya kolak       : { (st.get('pool') or {}).get('fee_ppm',0)/10000:.2f}% | payout tiap {pay.get('interval_secs',120)} detik | matang {bulat(pay.get('maturity_blocks',20160))} blok (7 hari)")
    L.append(f"Mode payout       : {pay.get('mode','-')} | minimal ambil {angka(pay.get('min_payout_atoms',100000000)/1e8, 8)} gantang")
    L.append(f"Tinggi blok       : {bulat(z0.get('height',0))} | target blok {z0.get('block_target_seconds',30)} detik | jaringan {(st.get('build') or {}).get('network','-')}")
    L.append(f"Total blok kolak  : {bulat(tot.get('blocks',0))} (matang {bulat(tot.get('blocks_matured',0))}) | total pemancing {bulat(tot.get('miners',0))}")
    L.append("")
    return L

def sulit_qpow():
    try:
        m = get("https://explorer.z0.network/api/page/mining")
        a = next((x for x in m.get("algorithms", []) if x.get("family") == "qpow"), {})
        return a.get("difficulty", 0)
    except Exception:
        return 0

def catat_saldo(w):
    """Catat saldo per jam UTC ke catatan-saldo.csv (satu baris per jam)."""
    now = time.time()
    jam = time.strftime("%Y-%m-%d %H", time.gmtime(now))
    b = w.get("balance") or {}
    saldo = (b.get("paid", 0) + b.get("payable", 0) + b.get("immature", 0) + (b.get("immature_next") or 0)) / 1e8
    rig = (w.get("rigs") or [{}])[0]
    mhs = rig.get("hashrate", 0) / 1e6
    shares = rig.get("shares", 0)
    start = int(now - (now % 3600))
    kredit = [x for x in (w.get("credits") or []) if start <= x.get("time", 0) <= now]
    blok = "|".join(f"{x.get('height')}:{x.get('amount', 0)/1e8:.8f}" for x in kredit)
    rata = (sum(x.get("amount", 0) for x in kredit) / len(kredit) / 1e8) if kredit else 0.0
    kolom = ["jam_utc", "saldo_z0", "tambah_z0", "hashrate_mhs", "shares", "sulit_qpow", "block_dapat", "hadiah_rata2_z0"]
    rows = []
    if os.path.exists(SALDO_CSV):
        with open(SALDO_CSV, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    if rows and rows[-1].get("jam_utc") == jam:
        rows.pop()
    base = float(rows[-1]["saldo_z0"]) if rows else saldo
    rows.append({
        "jam_utc": jam, "saldo_z0": f"{saldo:.8f}", "tambah_z0": f"{saldo-base:.8f}",
        "hashrate_mhs": f"{mhs:.2f}", "shares": shares, "sulit_qpow": f"{sulit_qpow():.0f}",
        "block_dapat": blok, "hadiah_rata2_z0": f"{rata:.8f}",
    })
    with open(SALDO_CSV, "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=kolom)
        wr.writeheader()
        wr.writerows(rows)

def laporan():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    avg_kh, up, sh, saldo, net, emisi, z0_day, harian_nyata, potong, w, st = data_z0()
    catat_saldo(w)

    ember_rp = saldo * 10_000   # cerita: 1 gantang = Rp 10.000
    dipakai = z0_day if z0_day > 0 else harian_nyata
    sumber = "kekuatan tarikan sekarang" if z0_day > 0 else "catatan tangkapan nyata di kolak (miner sedang istirahat)"

    harian_rp = max(500, int(round(dipakai * 10_000 / 500.0)) * 500)
    ikan = random.choice(IKAN)
    jumlah = random.randint(2, 5)
    total = harian_rp * jumlah
    bayar = ((total // 5000) + random.randint(1, 3)) * 5000
    kembali = bayar - total

    L = []
    L.append(f"=== LAPORAN MANCING KELUARGA - {ts} ===")
    L.append("")
    L.append(f"Hari {time.strftime('%A, %d %B %Y')} - catatan memancing jam {time.strftime('%H:%M')}")
    L.append("")
    L.append("--- CERITA: HASIL PANCINGAN ADI ---")
    L.append("Adi dan ayah pergi memancing di kolak pak Umar.")
    L.append(f"Ember Adi sekarang tercatat {angka(saldo, 8)} gantang (ikan yang sudah ditimbang).")
    L.append(f"Catatan tangkapan Adi: {sh}.")
    if potong:
        L.append("Catatan kolak: " + "; ".join(potong) + ".")
    L.append("")
    L.append("--- SOAL 1: BERAPA RUPIAH ISI EMBER ADI? ---")
    L.append(f"Di ember ada {angka(saldo, 8)} gantang. 1 gantang dihargai Rp 10.000.")
    L.append(f"Jawab: {angka(saldo, 8)} x Rp 10.000 = {rupiah(ember_rp)}")
    L.append("")
    L.append("--- SOAL 2: BERAPA HARI KUMPUL 1 GANTANG? ---")
    L.append(f"Tiap hari Adi dapat {angka(dipakai, 5)} gantang ({sumber}).")
    if dipakai > 0:
        hari = round(1/dipakai, 1)
        L.append(f"Jawab: 1 / {angka(dipakai, 5)} = {angka(hari, 1)} hari lagi.")
        L.append(f"Cek: {angka(dipakai, 5)} x {angka(hari, 1)} = {angka(dipakai * hari, 5)} (mendekati 1).")
    else:
        L.append("Jawab: 0 gantang/hari, jadi 1 gantang belum bisa dihitung harinya.")
    L.append("")
    L.append("--- SOAL 3: JUAL IKAN, BELI ALAT SEKOLAH ---")
    L.append(f"Adi menjual {ikan} hasil pancingan. Harga 1 ekor {rupiah(harian_rp)}, terjual {jumlah} ekor.")
    L.append(f"Bu membayar dengan uang {rupiah(bayar)}.")
    L.append("")
    L.append("--- JAWABAN ---")
    L.append(f"1) Total penjualan = {jumlah} x {rupiah(harian_rp)} = {rupiah(total)}")
    L.append(f"2) Uang kembali    = {rupiah(bayar)} - {rupiah(total)} = {rupiah(kembali)}")
    L.append(f"3) Ember Adi       = {angka(saldo, 8)} gantang (matang 7 hari, aturan kolak)")
    L.append("")
    L.extend(rincian(w, st, saldo))
    L.append("--- CATATAN PAK UMAR PEMILIK KOLAK (data resmi, aturan kolak tetap) ---")
    L.append(f"Nama panggilan pemancing: {NAMA_PANCINGAN}")
    L.append(f"Kekuatan tarikan  : {angka(avg_kh, 2)} ribu tarikan/detik (rata-rata)")
    L.append(f"Air kolak         : {angka(net, 2)} miliar tarikan/detik (jumlah semua pemancing)")
    L.append(f"Bagian kolak utama: {angka(emisi, 1)} ikan/hari (20% dari ikan yang dilepas)")
    L.append(f"Di ember Adi      : {angka(saldo, 8)} gantang (menunggu ditimbang 20.160 kali = 7 hari)")
    L.append("=" * 40)
    return "\n".join(L)

def git_push():
    for cmd in (["git", "add", "log-laporan.txt", "catatan-saldo.csv"],
                ["git", "commit", "-m", f"mancing {time.strftime('%Y-%m-%d %H:%M')}"],
                ["git", "pull", "--rebase", "-X", "theirs", "origin", "main"],
                ["git", "push"]):
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=DIR)
        if r.returncode != 0 and "nothing to commit" not in r.stdout:
            print("[git]", (r.stderr or r.stdout).strip()[:150])

def main():
    once = "--once" in sys.argv
    while True:
        txt = laporan()
        open(LAPORAN, "w", encoding="utf-8").write(txt + "\n")
        print(txt.splitlines()[0])
        git_push()
        if once:
            break
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
