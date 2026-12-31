"""Laporan harian anak SD - mancing & belanja alat sekolah.
Data resmi tetap dari pool Z0 (aturan Z0 tidak diubah), bahasa laporan: memancing.
Jalan di laptop (baca log-live.txt) atau di GitHub Actions (baca API pool).
Update tiap 5 menit -> log-laporan.txt -> push GitHub."""
import os, subprocess, sys, time, json, urllib.request, random
sys.stdout.reconfigure(encoding="utf-8")

DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(DIR, "log-live.txt")
LAPORAN = os.path.join(DIR, "log-laporan.txt")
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
    potong = []
    try:
        w = get(f"https://pool.z0.network/api/miner/{WORKER}")
        b = w["balance"]
        atoms = b["paid"] + b["payable"] + b["immature"] + (b["immature_next"] or 0)
        saldo = atoms / 1e8
        rig = (w.get("rigs") or [{}])[0]
        if not avg_kh and rig.get("hashrate"):
            avg_kh = rig["hashrate"] / 1000.0   # H/s -> KH/s
        if sh == "?" and rig.get("shares") is not None:
            sh = f"{rig['shares']} tangkapan, 0 lepas"
        if rig.get("last_share"):
            potong.append(f"terakhir mancing jam {time.strftime('%H:%M', time.localtime(rig['last_share']))}")
        kredit = w.get("credits") or []
        if len(kredit) >= 2:
            t0 = min(x["time"] for x in kredit)
            t1 = max(x["time"] for x in kredit)
            span_hari = max((t1 - t0) / 86400.0, 1e-9)
            total_z0 = sum(x["amount"] for x in kredit) / 1e8
            harian_nyata = total_z0 / span_hari
            potong.append(f"catatan {len(kredit)} tangkapan = {angka(total_z0, 8)} gantang selama {angka(span_hari, 3)} hari")
        else:
            harian_nyata = 0.0
    except Exception:
        saldo, harian_nyata = 0.0, 0.0
    try:
        st = get("https://pool.z0.network/api/stats")
        net = next(l for l in st["lanes"] if l["algo"] == "qpow")["hashrate"] / 1e9
    except Exception:
        net = 21.0
    emisi = 2522.8  # aturan Z0: 962 blok/hari x reward ~13.11 x 20% lane
    z0_day = avg_kh / 1e6 / net * emisi if avg_kh else 0.0
    return avg_kh, up, sh, saldo, net, emisi, z0_day, harian_nyata, potong

def rupiah(n):
    return "Rp " + angka(n, 0)

def laporan():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    avg_kh, up, sh, saldo, net, emisi, z0_day, harian_nyata, potong = data_z0()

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
        L.append(f"Jawab: 1 / {angka(dipakai, 5)} = {angka(1/dipakai, 1)} hari lagi.")
        L.append(f"Cek: {angka(dipakai, 5)} x {angka(dipakai * round(1/dipakai, 1), 5)} = {angka(dipakai * round(1/dipakai, 1), 5)} (mendekati 1).")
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
    L.append("--- CATATAN PAK UMAR PEMILIK KOLAK (data resmi, aturan kolak tetap) ---")
    L.append(f"Nama panggilan pemancing: {NAMA_PANCINGAN}")
    L.append(f"Kekuatan tarikan  : {angka(avg_kh, 2)} ribu tarikan/detik (rata-rata)")
    L.append(f"Air kolak         : {angka(net*1000, 0)} juta tarikan/detik (jumlah semua pemancing)")
    L.append(f"Bagian kolak utama: {angka(emisi, 1)} ikan/hari (20% dari ikan yang dilepas)")
    L.append(f"Di ember Adi      : {angka(saldo, 8)} gantang (menunggu ditimbang 20.160 kali = 7 hari)")
    L.append("=" * 40)
    return "\n".join(L)

def git_push():
    for cmd in (["git", "add", "log-laporan.txt"],
                ["git", "commit", "-m", f"mancing {time.strftime('%Y-%m-%d %H:%M')}"],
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
