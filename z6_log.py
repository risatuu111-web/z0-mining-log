"""Laporan harian anak SD - mancing & belanja alat sekolah.
Data resmi tetap dari pool Z0 (aturan Z0 tidak diubah), bahasa laporan: memancing.
Update tiap 5 menit -> log-laporan.txt -> push GitHub."""
import os, subprocess, sys, time, json, urllib.request, random
sys.stdout.reconfigure(encoding="utf-8")

DIR = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(DIR, "log-live.txt")
LAPORAN = os.path.join(DIR, "log-laporan.txt")
WORKER = "z0wcevqb1f58jm1"
INTERVAL = 300  # 5 menit

IKAN = ["Ikan Mas", "Ikan Nila", "Ikan Lele", "Ikan Gurame", "Ikan Patin",
        "Ikan Mujair", "Ikan Bawal", "Udang", "Ikan Gabus", "Ikan Sepat"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=20))

def data_z0():
    """Logika Z0 asli (tidak diubah): hashrate, share, saldo, network, estimasi."""
    avg_kh, up, sh = 0.0, 0, "?"
    if os.path.exists(LOG):
        for ln in reversed(open(LOG, encoding="utf-8", errors="replace").readlines()[-40:]):
            if "H/s" in ln and "avg" in ln:
                try:
                    a = ln.split("avg ")[1].split(",")[0]
                    up = ln.split("up ")[1].split("s)")[0]
                    raw = ln.split("shares sent ")[1].split(" |")[0]  # "19 ok 19 bad 0"
                    p = raw.split()
                    sh = f"{p[0]} tangkapan, {p[4]} lepas"
                    avg_kh = float(a.split()[0]) * (1000 if "MH/s" in a else 1)
                except Exception:
                    pass
                break
    try:
        w = get(f"https://pool.z0.network/api/miner/{WORKER}")
        b = w["balance"]
        atoms = b["paid"] + b["payable"] + b["immature"] + (b["immature_next"] or 0)
        saldo = atoms / 1e8
    except Exception:
        saldo = 0.0
    try:
        st = get("https://pool.z0.network/api/stats")
        net = next(l for l in st["lanes"] if l["algo"] == "qpow")["hashrate"] / 1e9
    except Exception:
        net = 21.0
    emisi = 2522.8  # aturan Z0: 962 blok/hari x reward ~13.11 x 20% lane
    z0_day = avg_kh / 1e6 / net * emisi if avg_kh else 0.0
    return avg_kh, up, sh, saldo, net, emisi, z0_day

def rupiah(n):
    return f"Rp {n:,.0f}".replace(",", ".")

def laporan():
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    avg_kh, up, sh, saldo, net, emisi, z0_day = data_z0()

    jajan_rp = int(z0_day * 10_000)      # cerita: 1 koin ~ Rp 10.000
    ikan = random.choice(IKAN)
    harga = max(2000, jajan_rp if jajan_rp > 0 else 5000)
    jumlah = random.randint(2, 5)
    total = harga * jumlah
    bayar = ((total // 5000) + random.randint(1, 3)) * 5000
    kembali = bayar - total

    L = []
    L.append(f"=== LAPORAN MANCING KELUARGA - {ts} ===")
    L.append("")
    L.append(f"Hari {time.strftime('%A, %d %B %Y')} - catatan memancing jam {time.strftime('%H:%M')}")
    L.append("")
    L.append("--- CERITA: HASIL PANCINGAN ADI ---")
    L.append("Adi dan ayah pergi memancing di kolak pak Umar.")
    L.append(f"Ember Adi sekarang tercatat {saldo:.8f} gantang (ikan yang sudah ditimbang).")
    L.append(f"Hari ini Adi memancing selama {up} detik dan mendapat {sh} tangkapan.")
    L.append("")
    L.append("--- SOAL 1: KAPAN PENUH 1 GANTANG? ---")
    L.append(f"Adi ingin mengumpulkan 1 gantang ikan. Tiap hari dapat {z0_day:.5f} gantang.")
    if z0_day > 0:
        L.append(f"1 gantang / {z0_day:.5f} gantang per hari = {1/z0_day:.0f} hari lagi.")
    else:
        L.append("Hari ini Adi belum turun ke kolak, jadi belum ada tangkapan.")
    L.append("")
    L.append("--- SOAL 2: JUAL IKAN, BELANJA ALAT SEKOLAH ---")
    L.append(f"Adi menjual {ikan} hasil pancingan ke Bu. Bu memberi uang {rupiah(bayar)}.")
    L.append(f"Harga {ikan} = {rupiah(harga)} per ekor. Terjual {jumlah} ekor.")
    L.append("")
    L.append("--- JAWABAN ---")
    L.append(f"1) Total penjualan = {jumlah} x {rupiah(harga)} = {rupiah(total)}")
    L.append(f"2) Uang kembali    = {rupiah(bayar)} - {rupiah(total)} = {rupiah(kembali)}")
    L.append(f"3) Ember Adi       = {saldo:.8f} gantang (gantang dihitung matang 7 hari, aturan kolak)")
    L.append("")
    L.append("--- CATATAN PAK UMAR PEMILIK KOLAK (data resmi, aturan kolak tetap) ---")
    L.append(f"Nama panggilan pemancing: {WORKER}.rig1")
    L.append(f"Kekuatan tarikan  : {avg_kh:.2f} ribu tarikan/detik (rata-rata)")
    L.append(f"Air kolak         : {net*1000:.0f} juta tarikan/detik (jumlah semua pemancing)")
    L.append(f"Bagian kolak utama: {emisi:,.1f} ikan/hari (20% dari ikan yang dilepak)".replace(",", "."))
    L.append(f"Di ember Adi      : {saldo:.8f} gantang (menunggu ditimbang 20.160 kali = 7 hari)")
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
