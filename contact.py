#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess
import sys
import os

# ── Bahasa / Language (id|en) ─────────────────
import pathlib as _pathlib
def _load_lang():
    env = os.environ.get('WIFUX_LANG', '').strip().lower()
    if env in ('id', 'en'):
        return env
    try:
        val = (_pathlib.Path.home() / '.WiFuX' / 'lang').read_text(encoding='utf-8').strip().lower()
        if val in ('id', 'en'):
            return val
    except Exception:
        pass
    # Deteksi bahasa sistem perangkat (Android locale)
    try:
        import subprocess as _sp
        for _prop in ('persist.sys.locale', 'ro.product.locale', 'persist.sys.language'):
            _loc = _sp.run(['getprop', _prop], capture_output=True, text=True, timeout=3).stdout.strip().lower()
            if _loc:
                return 'id' if _loc.startswith(('id', 'in')) else 'en'
    except Exception:
        pass
    import locale as _locale
    _loc = (_locale.getdefaultlocale()[0] or '').lower()
    if _loc:
        return 'id' if _loc.startswith(('id', 'in')) else 'en'
    return 'id'
LANG = _load_lang()
def tr(id_text, en_text):
    return id_text if LANG == 'id' else en_text

# ─────────────────────────────────────────────
#  Social Media Links — CrackMe
# ─────────────────────────────────────────────
CONTACTS = {
    1: {"name": "Facebook",   "url": "https://m.facebook.com/Ojo.Dumeh.Gan"},
    2: {"name": "Instagram",  "url": "https://www.instagram.com/_syaiful_arif"},
    3: {"name": "Telegram",   "url": "https://t.me/crv9x"},
    4: {"name": "GitHub",     "url": "https://github.com/GsmXteaM77"},
    5: {"name": "WhatsApp",   "url": "https://wa.me/6285926412675"},
}

# ─────────────────────────────────────────────

def banner():
    # Bersihkan layar dan riwayat biar tidak ada jejak
    sys.stdout.write('\033[2J\033[3J\033[H')
    print('''\033[1;32m
 ██████╗ ███████╗███╗   ███╗
██╔════╝ ██╔════╝████╗ ████║
██║  ███╗███████╗██╔████╔██║
██║   ██║╚════██║██║╚██╔╝██║
╚██████╔╝███████║██║ ╚═╝ ██║
 ╚═════╝ ╚══════╝╚═╝     ╚═╝\033[0m
  \033[1;33mGSMXTEAM\033[0m \033[0;32m| Author: GsmXteaM (CrackMe)\033[0m
''')

def show_menu():
    print('\033[1;34m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m')
    print('\033[1;33m  ' + tr('Kontak GSMXTEAM — Pilih Platform', 'Contact GSMXTEAM — Choose a Platform') + '\033[0m')
    print('\033[1;34m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m')
    print()
    for num, info in CONTACTS.items():
        print(
            f"  \033[1;36m[\033[1;32m{num}\033[1;36m]\033[0m"
            f"  \033[1;33m{info['name']}\033[0m"
        )
    print()
    print(f"  \033[1;36m[\033[1;31m0\033[1;36m]\033[0m  \033[1;31m" + tr('Keluar', 'Exit') + "\033[0m")
    print()
    print('\033[1;34m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\033[0m')
    print()

def open_url(url):
    cmds = []
    if os.getuid() == 0:
        # Dari menu WiFuX contact berjalan sebagai root; termux-open-url gagal
        # sebagai root, jadi buka lewat intent Android untuk user 0
        cmds.append(['su', '-c', f'am start --user 0 -a android.intent.action.VIEW -d "{url}"'])
    cmds += [['termux-open-url', url],
             ['am', 'start', '-a', 'android.intent.action.VIEW', '-d', url],
             ['xdg-open', url]]
    for cmd in cmds:
        try:
            result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if result.returncode == 0:
                return True
        except Exception:
            continue
    print(f"\033[1;33m[i]\033[0m \033[1;37m{tr('Tidak bisa membuka aplikasi. Kunjungi manual:', 'Could not open app. Visit manually:')}\033[0m")
    print(f"    \033[1;32m{url}\033[0m")
    return False

def goodbye():
    print()
    print('\033[1;36m╭──────────────────────────────────────────╮\033[0m')
    print(f'\033[1;36m│\033[0m        \033[1;32m{tr('Sampai jumpa! — Stay With GSMXTEAM', 'See you! — Stay With GSMXTEAM')}\033[0m          \033[1;36m│\033[0m')
    print('\033[1;36m╰──────────────────────────────────────────╯\033[0m')
    print()

def main():

    while True:
        banner()
        show_menu()
        try:
            choice = input(
                f"\033[1;37m[\033[1;33m?\033[1;37m] {tr('Pilih platform:', 'Select a platform:')} \033[1;36m-> \033[0m"
            ).strip()

            if choice in ('0', 'q', 'exit', ''):
                goodbye()
                sys.exit(0)

            num = int(choice)

            if num not in CONTACTS:
                print(f"\n\033[1;31m[!]\033[0m \033[1;37m{tr('Opsi tidak valid. Masukkan nomor antara 1 dan', 'Invalid option. Enter a number between 1 and')} {len(CONTACTS)}.\033[0m\n")
                continue

            selected = CONTACTS[num]
            print()
            for frame in ['|', '/', '-', '\\', '|', '/', '-', '\\']:
                sys.stdout.write(f"\r\033[1;36m[{frame}]\033[0m \033[1;33m{tr('Membuka', 'Opening')}\033[0m \033[1;32m{selected['name']}\033[0m\033[1;37m...\033[0m")
                sys.stdout.flush()
                __import__('time').sleep(0.08)
            sys.stdout.write(f"\r\033[1;32m[+]\033[0m \033[1;33m{tr('Membuka', 'Opening')}\033[0m \033[1;32m{selected['name']}\033[0m\033[1;37m...    \033[0m\n")
            print()

            open_url(selected['url'])

            print(f"\033[1;32m[+]\033[0m \033[1;37m{tr('Selesai!', 'Done!')}\033[0m")
            print()

            again = input(
                f"\033[1;37m[\033[1;33m?\033[1;37m] {tr('Buka platform lain?', 'Open another platform?')} \033[1;36m[Y/n] -> \033[0m"
            ).strip().lower()

            if again in ('n', 'no'):
                goodbye()
                sys.exit(0)

            print()

        except ValueError:
            print(f"\n\033[1;31m[!]\033[0m \033[1;37m{tr('Hanya angka. Masukkan antara 1 dan', 'Numbers only. Enter between 1 and')} {len(CONTACTS)}.\033[0m\n")
        except (KeyboardInterrupt, EOFError):
            print()
            goodbye()
            sys.exit(0)

if __name__ == '__main__':
    main()
