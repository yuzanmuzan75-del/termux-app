#!/usr/bin/env python3
"""Lab lokal: simulasi penyerangan login DULU, penambalan TERAKHIR.

Semua serangan hanya melawan layanan login simulasi milik kita sendiri
di file ini. Tidak menghubungi situs mana pun. Tujuannya riset pertahanan:
ukur serangan sebelum ditambal, terapkan tambalan, ukur lagi sesudahnya.
"""

import hashlib
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import assess

def h(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


# ---------- Layanan login versi RENTAN (sebelum tambalan) ----------
class VulnerableLogin:
    def __init__(self):
        self.users = {
            "budi@gmail.com": h("budi123"),        # password lemah
            "sari@gmail.com": h("KucingOren!9"),   # password kuat, dipakai ulang
            "agus@gmail.com": h("agus2024"),
        }
        self.accounts_created = 0

    def login(self, email, password):
        if email not in self.users:
            return "Email tidak terdaftar"          # bocor: enumerasi akun
        if self.users[email] != h(password):
            return "Password salah"
        return "OK"

    def signup(self, email):
        self.accounts_created += 1                  # tanpa cek temp mail
        self.users[email] = h("password123")
        return "OK"


# ---------- Layanan login versi DITAMBAL ----------
class PatchedLogin:
    MAX_FAILS = 5

    def __init__(self):
        self.users = {
            "budi@gmail.com": h("budi123"),
            "sari@gmail.com": h("KucingOren!9"),
            "agus@gmail.com": h("agus2024"),
        }
        self.fails = {}          # (email, ip) -> jumlah gagal
        self.accounts_created = 0

    def login(self, email, password, ip="1.2.3.4"):
        key = (email, ip)
        if self.fails.get(key, 0) >= self.MAX_FAILS:
            return "Terlalu banyak percobaan, coba lagi nanti / verifikasi MFA"
        ok = email in self.users and self.users[email] == h(password)
        if not ok:
            self.fails[key] = self.fails.get(key, 0) + 1
            return "Email atau password salah"      # pesan umum, anti-enumerasi
        self.fails[key] = 0
        return "OK"

    def signup(self, email, ip="1.2.3.4", device_accounts=0):
        req = dict(email=email, has_mx=True, domain_age_days=3000,
                   vpn_or_datacenter_ip=False,
                   accounts_on_device=device_accounts,
                   signups_this_hour_ip=self.accounts_created + 1)
        decision, score, _ = assess(req, strict=True)
        if decision == "DITOLAK":
            return "DITOLAK sistem anti-temp-mail"
        self.accounts_created += 1
        self.users[email] = h("password123")
        return "OK"


WORDLIST = ["123456", "password", "budi123", "budi2024", "qwerty",
            "letmein", "admin", "budi1234", "rahasia", "budi"]
LEAKED_PAIRS = [("sari@gmail.com", "KucingOren!9"),   # password dipakai ulang
                ("agus@gmail.com", "passwordlama"),
                ("budi@gmail.com", "salahterus")]


def attack_brute_force(svc, patched=False):
    for i, pw in enumerate(WORDLIST, 1):
        r = svc.login("budi@gmail.com", pw) if not patched \
            else svc.login("budi@gmail.com", pw)
        if r == "OK":
            return f"BERHASIL di percobaan ke-{i}, password ketemu"
        if "Terlalu banyak" in r:
            return f"DIBLOKIR di percobaan ke-{i} (rate limit + MFA)"
    return "gagal, wordlist habis"


def attack_stuffing(svc, patched=False):
    hits = 0
    for email, pw in LEAKED_PAIRS:
        if svc.login(email, pw) == "OK":
            hits += 1
    return f"{hits} dari {len(LEAKED_PAIRS)} pasangan bocoran berhasil masuk"


def attack_enumeration(svc, patched=False):
    r_exist = svc.login("budi@gmail.com", "tebakan")
    r_ghost = svc.login("tidakada@gmail.com", "tebakan")
    if r_exist != r_ghost:
        return f"BOCOR: pesan beda ('{r_exist}' vs '{r_ghost}')"
    return f"AMAN: pesan sama ('{r_exist}')"


def attack_signup_flood(svc, patched=False):
    created = 0
    for i in range(10):
        email = f"temp{i}@tempmail.com"
        r = svc.signup(email, device_accounts=created) if patched \
            else svc.signup(email)
        if r == "OK":
            created += 1
    return f"{created} dari 10 akun temp mail berhasil dibuat"


def run(title, svc, patched):
    print(title)
    print("  1. Brute force password lemah :", attack_brute_force(svc, patched))
    print("  2. Credential stuffing        :", attack_stuffing(svc, patched))
    print("  3. Enumerasi akun             :", attack_enumeration(svc, patched))
    print("  4. Banjir daftar temp mail    :", attack_signup_flood(svc, patched))
    print()


def main():
    print("=== FASE 1: PENYERANGAN (sebelum tambalan) ===")
    run("Layanan login rentan:", VulnerableLogin(), patched=False)
    print("=== FASE 2: PENAMBALAN ===")
    print("  - Rate limit 5x gagal per akun+IP, lalu kunci + MFA")
    print("  - Pesan error umum, tidak membedakan email ada/tidak")
    print("  - Daftar akun melewati skor risiko anti-temp-mail (lab.py)")
    print("  - (Di dunia nyata tambah: password kuat unik + MFA untuk pengguna)")
    print()
    print("=== FASE 3: SERANGAN YANG SAMA, SESUDAH TAMBALAN ===")
    run("Layanan login ditambal:", PatchedLogin(), patched=True)
    print("Catatan jujur: credential stuffing dengan password yang benar")
    print("dan dipakai ulang tetap bisa masuk; obatnya MFA + password unik,")
    print("bukan rate limit. Tambalan mengurangi serangan, bukan menghapusnya.")


if __name__ == "__main__":
    main()
