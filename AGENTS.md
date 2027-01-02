# AGENTS.md — Z0-xyz (aturan proyek untuk agent)

## Identitas proyek
- Repo publik: `risatuu111-web/z0-mining-log` (branch `main`).
- Mining Z0 QPoW milik user: pool `https://pool.z0.network`, worker `z0wcevqb1f58jm1`, rig `rig1`.
- Bahasa: Indonesia, gaya terse.

## Perintah
```bash
# sekali jalan di GPU Linux baru (setup + systemd/nohup + mine)
curl -fsSL https://raw.githubusercontent.com/risatuu111-web/z0-mining-log/main/x.py | sudo python3 - z0wcevqb1f58jm1 rig1

# manual
python3 x.py <z0w...|z01...> [rig]   # default: setup + start
python3 x.py mine                    # foreground loop (dipakai systemd)
python3 x.py report --worker z0w... [--loop 60]
python3 x.py test                    # self-check
```
- Cek live: `systemctl status z0-miner`, `journalctl -u z0-miner -f`.
- Pool API: `https://pool.z0.network/api/miner/z0wcevqb1f58jm1`, `https://pool.z0.network/api/stats`.

## File env (JANGAN commit)
| File | Isi |
|---|---|
| `.env` | Z0 wallet+pool: `Z0_ADDRESS`, `Z0_WORKER`, `Z0_POOL`, `Z0_POOL_API`, `Z0_WALLET_MNEMONIC`, `Z0_WALLET_PASSPHRASE` |
| `.env.ecohash` | EcoHash: `ECOHASH_API_KEY` (secret), ref code, region, image |
| `.env.clore` | Clore.ai: `CLORE_API_KEY`, order/server, SSH, tarif |
| `*.example` | template tanpa secret |

Aturan:
- Mnemonic/passphrase/API key tidak boleh masuk repo, log, commit, atau chat.
- `.gitignore` sudah abaikan `.env`, `.env.ecohash`, `.env.clore`, `miner/`, `*.zip`, `log*`.
- Push ke repo: `git add` file spesifik, jangan `git add -A`. Tarik dulu `git pull --rebase origin main` sebelum push.

## Data & skrip
- `z1_monitor.py` cek worker pool; `z2_setup.py` tulis `mine.bat` Windows; `z3_hitung.py` estimasi Z0/hari; `z4_supply.py` supply; `z6_log.py` laporan + `catatan-saldo.csv`.
- `catatan-mining-2027.csv` log token SafeTrade (10 token); `log-laporan.txt` naratif.
- Laporan fetch SafeTrade wajib `curl.exe`/UA browser; request terlalu cepat kena 404/500.
- Jangan halu data pasar. Verifikasi via API nyata; tulis asumsi eksplisit.

## Batas
- Ini proyek mining/wallet milik user. Tidak ada izin untuk menyerang layanan pihak ketiga (EcoHash, SafeTrade, pool, exchange). Tools hexstrike hanya untuk target milik sendiri atau yang punya authorization tertulis.

## Lokal-first & skill (WAJIB)
- Semua data proyek dikelola lokal di laptop ini; dilarang kirim/upload isi percakapan, file lokal, secret, `.env*`, atau hasil scan ke pihak ketiga.
- Sebelum aksi operasional: muat skill panel `z0-miner-ops` (mining/Z0/GPU) atau `hexstrike-hacker` (recon/scan/CTF target sah).
- Belajar semua topik boleh (edukasi), target tetap milik sendiri/lab/CTF/berizin; catat temuan di file lokal.
- Aturan lengkap: `C:\Users\risat\Desktop\ATHO-xyz\AGENTS.md` dan `.opencode\skills\`. Lihat aturan root, bukan duplikat.
