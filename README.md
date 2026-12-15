<div align="center">

```
██╗    ██╗██╗███████╗██╗   ██╗██╗  ██╗
██║    ██║██║██╔════╝██║   ██║╚██╗██╔╝
██║ █╗ ██║██║█████╗  ██║   ██║ ╚███╔╝
██║███╗██║██║██╔══╝  ██║   ██║ ██╔██╗
╚███╔███╔╝██║██║     ╚██████╔╝██╔╝ ██╗
 ╚══╝╚══╝ ╚═╝╚═╝      ╚═════╝ ╚═╝  ╚═╝
```

**WiFuX Premium v3.5** — WPS Security Auditing Tool for Android / Termux

👾 **GSMXTEAM — Reverse Engineer**

[![Version](https://img.shields.io/badge/version-3.4-brightgreen)](https://github.com/GsmXteaM77/WiFuX)
[![Platform](https://img.shields.io/badge/platform-Android%20%2F%20Termux-blue)](https://termux.dev)
[![Python](https://img.shields.io/badge/python-3.x-yellow)](https://www.python.org)
[![License](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![Visitors](https://visitor-badge.laobi.icu/badge?page_id=GsmXteaM77.wifux)](https://github.com/GsmXteaM77/WiFuX)

</div>

---

## Tentang WiFuX

WiFuX adalah tool audit keamanan WPS (Wi-Fi Protected Setup) untuk Android yang berjalan di Termux. Tool ini mengotomatiskan pengujian Pixie Dust dan Bruteforce PIN terhadap router yang mengaktifkan WPS, supaya pemilik jaringan bisa mengevaluasi kekuatan routernya sendiri.

Versi **3.5** adalah rilis source bersih oleh **GsmXteaM (CrackMe)**: `main.py` dan `w1.py` yang sebelumnya ter-obfuscation (marshal bytecode) sudah di-decompile kembali menjadi source Python yang terbaca, tanpa obfuscation lagi, sehingga bisa dijalankan di Python modern dan diedit bebas.

> Gunakan hanya pada jaringan milik sendiri atau yang kamu punya izin tertulis untuk menguji. Be ethical hacking, not a criminal.

<div align="center">
  <img src="public/Screenshot_WiFuX_v3.png" alt="WiFuX screenshot" width="420">
</div>

---

## Fitur

| Fitur | Keterangan |
|---|---|
| Pixie Dust | Serangan offline memakai `pixiewps` dari data handshake WPS |
| Bruteforce PIN | Serangan online PIN WPS dengan deteksi lock dan jeda otomatis |
| Push Button (PBC) | Mode tombol WPS fisik router |
| Scan jaringan | Daftar AP WPS di sekitar beserta model dan status rentan |
| Generator PIN | Algoritma PIN dari MAC (pin24/pin28/pin32, D-Link, ASUS, dan lain-lain) |
| Menu interaktif + pilih bahasa Indonesia/English (menu L, tersimpan) | `wifux menu` tanpa langsung menyerang |
| Sesi & resume | Sesi bruteforce tersimpan dan bisa dilanjutkan |
| Laporan | Laporan hasil dalam format HTML, TXT, dan JSON |
| Engine lama | `wifux old` menjalankan engine v1 (`w1.py`) |
| Deteksi lockout | Hitung WSC NACK per BSSID (`~/.WiFuX/lockout.json`), peringatan berhenti/reboot router mulai NACK ke-3, bersih otomatis saat berhasil |
| Riwayat & Laporan (menu H) | Daftar jaringan terbuka tersimpan + ekspor laporan HTML/TXT/JSON dari menu |
| Profil Target (menu P) | Simpan BSSID + mode favorit (`~/.WiFuX/profiles.json`), jalankan/hapus dari menu |
| Audit Pasif (menu A / `--passive-audit`) | Scan saja tanpa serangan, skor kerentanan WPS 0-100 per jaringan |
| Notifikasi update Premium | Menu mengecek segera setiap dibuka dan memberi tahu bila ada update, diam saat offline |
| Perangkat Aktif di Router (menu M) | Pantau perangkat terhubung di router (IP/MAC/status AKTIF/LAMA dwibahasa) dengan refresh |
| Halaman Router (menu R) | Membuka admin router otomatis dari gateway terdeteksi |
| Status Lisensi (menu S) | Kartu Premium: pemilik, ID perangkat, masa berlaku kunci |
| Tema Premium (menu T) | 30 warna dwibahasa, banner WIFUX ikut warna tema |
| Perintah global | Sekali install, perintah `wifux` bisa dipanggil dari folder mana pun |

---

## Syarat

- Perangkat Android dengan root aktif (KernelSU / Magisk / APatch), termasuk root sementara
- [Termux](https://termux.dev) terpasang dan sudah diberi izin root di manager
- Interface WiFi yang bisa dipakai root, umumnya `wlan0`
- Paket: `python`, `wpa-supplicant`, `pixiewps`, `iw`, `tsu`

---

## Instalasi

### Metode 1 — Satu Perintah (Disarankan)

```bash
curl -sLo installer.sh https://raw.githubusercontent.com/GsmXteaM77/WiFuX/main/installer.sh && bash installer.sh
```

Installer akan memperbarui paket, memasang dependensi, clone repo ini, dan mendaftarkan perintah global `wifux`.

### Metode 2 — Manual

```bash
pkg update && pkg upgrade -y
pkg install root-repo git tsu python wpa-supplicant pixiewps iw -y
git clone https://github.com/GsmXteaM77/WiFuX
cd WiFuX
bash install.sh
```

---

## Perintah

| Perintah | Keterangan |
|---|---|
| `wifux` | Jalankan WiFuX default (wlan0 + Pixie Dust) |
| `wifux menu` | Buka menu interaktif tanpa auto-attack |
| `wifux old` | Jalankan engine lama (`w1.py`) |
| `wifux update` | Tarik update terbaru dari GitHub |
| `wifux help` | Panduan bantuan interaktif bawaan |
| `wifux fix` | Perbaiki masalah root / superuser |
| `wifux contact` | Kontak developer |

---

## Contoh Pemakaian

Scan lalu serang jaringan di sekitar:

```bash
wifux
```

Pixie Dust ke router tertentu:

```bash
wifux -i wlan0 -b <BSSID> -K
```

Bruteforce PIN ke router tertentu:

```bash
wifux -i wlan0 -b <BSSID> -B
```

Pixie Dust tanpa mengubah pengaturan WiFi Android:

```bash
wifux -i wlan0 -K --dts
```

Lihat dan lanjutkan sesi sebelumnya:

```bash
wifux --list-sessions
wifux -i wlan0 --resume-session <BSSID>
```

Buat laporan HTML setelah berhasil:

```bash
wifux -i wlan0 -b <BSSID> -K --html-report
```

Referensi argumen lengkap: jalankan `wifux help` lalu pilih opsi 5.

---

## Pemecahan Masalah

**"No superuser binary detected"**

Jalankan perbaikan bawaan dulu:

```bash
wifux fix
```

Kalau masih gagal, pastikan root aktif (KernelSU/Magisk/APatch), Termux sudah diberi izin root di manager, dan `sudo`/`tsu` berjalan di Termux, lalu ulangi `wifux fix`.

**Masalah umum**

| Masalah | Solusi |
|---|---|
| Error "Run it as root" | Jalankan `su` dulu, lalu ulangi |
| "Unable to up interface" | Cek nama interface dengan `ip link show` |
| wpa_supplicant crash | Jalankan `pkill wpa_supplicant`, lalu ulangi |
| Tidak ada jaringan WPS | Matikan Location/GPS, toggle WiFi off lalu on |
| Router terus mengunci (NACK berulang) | Berhenti mencoba, reboot router, lalu coba sekali; atau tambah `-d 3` / `--lock-delay 120` |
| WiFi terblokir rfkill | Pakai `--handle-rfkill` atau `rfkill unblock wifi` |
| Pixie Dust tidak berhasil | Router mungkin tidak rentan, ganti ke Bruteforce (`-B`) |

---

## Changelog

Lihat [CHANGELOG.md](CHANGELOG.md) untuk daftar perubahan antar versi.

---

## Disclaimer

WiFuX disediakan untuk edukasi dan pengujian keamanan yang sah. Kamu bertanggung jawab penuh memastikan punya izin menguji jaringan apa pun. Author tidak bertanggung jawab atas penyalahgunaan, kerusakan, atau konsekuensi hukum dari pemakaian tool ini.

---

## Lisensi

Proyek ini berlisensi MIT. Lihat [LICENSE](LICENSE).

---

## Author

**GsmXteaM (CrackMe)**

| Platform | Link |
|---|---|
| GitHub | [GsmXteaM77](https://github.com/GsmXteaM77) |
| Facebook | [Ojo.Dumeh.Gan](https://m.facebook.com/Ojo.Dumeh.Gan) |
| Instagram | [_syaiful_arif](https://www.instagram.com/_syaiful_arif) |
| Telegram | [@crv9x](https://t.me/crv9x) |
| WhatsApp | [GsmXteaM](https://wa.me/6285926412675) |

Be Ethical Hacking — Reverse Engineering

---

<div align="center">
Kalau WiFuX bermanfaat, pertimbangkan memberi star di GitHub.<br>
Itu membantu proyek ini berkembang.
</div>

## Kunci Izin

WiFuX v3.5 memerlukan kunci izin offline per perangkat dari GsmXteaM. Saat pertama dibuka, WiFuX menampilkan ID perangkat; kirim ID tersebut lewat WhatsApp/Telegram untuk meminta kunci. Kunci tersimpan di perangkat dan tidak bisa dipakai di perangkat lain.
