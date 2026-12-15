# Changelog

All notable changes to WiFuX are documented in this file.

---

## v3.6 — 2026-12-15

- Versi Final: teks bantuan dirapikan tidak keluar layar, link GitHub GsmXteaM77 di help, footer Stay With Reverse Engineering dwibahasa dua baris.

## v3.5 — 2026-12-15

- Menu [M] Perangkat Aktif di Router (kode menu 11 Reverse_Wifi: ping sweep paralel 50 pekerja, ARP empat jalur, penyaring host hantu, vendor MAC, peran Gateway/Perangkat ini/Perangkat lain, hasil terakhir tersimpan), menu [R] menampilkan MAC/model router dan bantuan user/pass default 28 merek, legenda tanda jaringan dwibahasa, banner sekali saja tanpa jejak, daftar rentan Pixie Dust ditambah AirLive/Alfa/Arris dan vulnwsc.txt digabung dari OneShot-Extended menjadi 689 entri, menu [7] menampilkan semua model.

## v3.4 — 2026-12-15

- WiFuX Premium lengkap: kunci dengan masa berlaku (30/90/365 hari/selamanya) dan nama pemilik, menu [S] Status Lisensi, sapaan pemilik di header, menu [T] Tema Premium 30 warna dwibahasa, banner WIFUX ikut warna tema, laporan HTML Premium, notifikasi update Premium, menu [R] Halaman Router otomatis membuka admin router dari gateway terdeteksi, menu [M] Monitor Live WiFi memantau perangkat terhubung (IP/MAC/status) dengan refresh. Kunci lama tetap berlaku selamanya, status Monitor Live dwibahasa AKTIF/LAMA.

## v3.3 — 2026-12-15

- WiFuX Premium: semua fitur hanya untuk pengguna Premium dengan kunci izin dari GsmXteaM; status Premium tampil di menu, kunci lama tetap berlaku.

## v3.2 — 2026-12-15

- Kunci izin offline per perangkat: WiFuX menampilkan ID perangkat dan hanya berjalan setelah kunci izin dari GsmXteaM dimasukkan; kunci tersimpan di `~/.WiFuX/license` dan tidak bisa dipakai di perangkat lain.
- Layar kunci izin berbentuk menu kontak berwarna: [1] WhatsApp (hijau) dan [2] Telegram (cyan) membuka kontak dengan ID perangkat terisi otomatis, [3] Masukkan kunci izin, [0] Keluar; URL disembunyikan, cukup tulisan WhatsApp dan Telegram, tersinkron di `main.py` dan `w1.py`.

## v3.1 — 2026-12-15

- Menu Pilih Bahasa Indonesia/English (menu L), tersimpan di `~/.WiFuX/lang`, tersinkron di menu, scan, help, contact, laporan, `--help`, dan engine lama `w1.py`.
- Deteksi lockout otomatis: hitung WSC NACK per BSSID, peringatan berhenti/reboot router mulai NACK ke-3, bersih saat berhasil.
- Menu Riwayat & Laporan (H): daftar jaringan terbuka tersimpan dan ekspor HTML/TXT/JSON dari menu.
- Cek update otomatis saat menu dibuka (maksimal 1x per 6 jam, diam saat offline).
- Menu Profil Target (P): simpan label, BSSID, dan mode serangan router sendiri.
- Menu Audit Pasif (A) / `--passive-audit`: scan saja dengan skor kerentanan WPS 0-100, tanpa serangan.
- Perbaikan bug audit: EOF/Ctrl+D keluar bersih tanpa traceback, validasi BSSID/interface/PIN, kontak WhatsApp/Telegram terbuka dari menu root, banner persis repo asli, Ctrl+C di pilihan target bersih, screenshot v3.0 di README dan situs.

## v3.0 — 2026

### Clean Source Release by GsmXteaM

- Decompiled the formerly obfuscated `main.py` (Python 3.14) and `w1.py` (Python 3.13) back to clean, readable source
- No more marshal/obfuscation: the script runs on any modern Python version
- Branding unified to GsmXteaM (CrackMe) / GsmXteaM77
- Install method now points to https://github.com/GsmXteaM77/WiFuX
- Lockout detection: counts WSC NACK per BSSID in `~/.WiFuX/lockout.json`, warns from the 3rd NACK to stop/reboot the router, cleared on success (main + w1)
- History & Reports menu [H]: saved cracked networks with HTML/TXT/JSON export from the menu
- Target Profiles menu [P]: save BSSID + mode in `~/.WiFuX/profiles.json`, run/delete from the menu
- Passive Audit menu [A] / `--passive-audit`: scan-only WPS vulnerability score 0-100 per network, no attack
- Automatic update check on menu open (throttled to once per 6 hours, silent offline)
- Indonesian/English language menu [L], synced across menu, scan, help, contact, reports, and the legacy engine

---

## v2.0 — 2026

### Core Engine

- Rewrote the main engine (`main.py`) from scratch with improved architecture
- Replaced the monolithic v1 script with a structured, modular codebase
- Added `NetworkAddress` class for clean MAC address handling
- Improved WPS handshake handling and socket timeout management
- Fixed zombie process accumulation during long attack sessions
- Fixed session resume logic that caused incorrect PIN offset on restart
- Improved wpa_supplicant lifecycle management to prevent crashes

### Global Command System

- Added `wifux` as a globally registered Termux command via `$PREFIX/bin`
- `wifux` — run with default settings (wlan0 + Pixie Dust)
- `wifux menu` — open interactive menu without triggering auto-attack
- `wifux old` — run the legacy v1 engine (w1.py) for compatibility
- `wifux update` — pull latest updates from GitHub and re-apply setup
- `wifux help` — open the built-in interactive help guide
- `wifux fix` — launch the root/superuser repair script
- `wifux contact` — open the developer contact menu

### Installer

- Added `installer.sh` — one-command fresh install from GitHub
- Added `install.sh` — local setup script for manual installs and updates
- Both installers display a post-install command reference panel
- `wifux update` internally re-runs `install.sh` to keep the command fresh

### Built-in Help Guide (`help.py`)

- Added `help.py` — a full interactive help guide with 9 sections
- Section 1: What is WiFuX — introduction and overview
- Section 2: Installation steps
- Section 3: How to find your WiFi interface
- Section 4: All attack modes explained (Pixie Dust, Bruteforce, PBC)
- Section 5: Full command argument reference (A-Z)
- Section 6: Copy-paste usage examples
- Section 7: Troubleshooting common errors
- Section 8: Warnings and legal notice
- Section 9: Quick reference for all `wifux` commands

### Contact (`contact.py`)

- Added `contact.py` — interactive menu to open social media links in browser
- Supports: Facebook, Instagram, Telegram, GitHub, Telegram Group
- Uses `termux-open-url` with fallback to `xdg-open`

### Root Fix (`fix.sh`)

- Added `fix.sh` — automated root/superuser repair for Termux
- Removes conflicting `tsu` binaries
- Installs `sudo` framework
- Scans known root binary paths (Magisk, KernelSU, system xbin, etc.)
- Offers to launch a root shell if a valid binary is found

### Attack Features (new in v2)

- Added session save and resume (`--list-sessions`, `--resume-session`)
- Added HTML, CSV, and JSON report generation
- Added MAC address changing per attempt (`-M`)
- Added recurring delay support (`--recurring-delay X:Y`)
- Added signal analysis before attack (`--signal-analysis`)
- Added vulnerability check before attack (`--check-vuln`)
- Added Pixie Dust vulnerable router list (`--pixie-list`)
- Added full router model database viewer (`--list-all-models`)
- Added auto vulnerable device tracking (`--auto-vuln-list`)
- Added rfkill auto-unblock (`--handle-rfkill`)
- Added MediaTek WiFi driver support (`--mtk-wifi`)
- Added weak WPS algorithm detection (`--detect-weak-algo`)

### UI and Output

- Redesigned banner and startup output
- Added color-coded status indicators throughout
- Cleaner scan table layout for network listing
- Consistent progress display during attacks

---

## v1.0 — 2025

- Initial release
- Basic Pixie Dust and Bruteforce attack support
- Single-file script (`w1.py`) based on the OneShot WPS framework
- Termux / Android compatible
- No global command — required manual `python w1.py` invocation
- No session management
- No reporting
- No built-in help system
