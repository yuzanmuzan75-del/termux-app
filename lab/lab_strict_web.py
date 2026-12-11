#!/usr/bin/env python3
"""Lab lokal: web login seketat situs kasus temp-mail, lalu diserang.

Semua hanya simulasi di komputer sendiri dengan akun dummy.
Tujuannya melihat serangan mana yang tertahan oleh tiap lapisan.
"""

import hashlib
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import assess


def h(pw):
    return hashlib.sha256(pw.encode()).hexdigest()


class StrictLogin:
    MAX_FAILS = 5
    # Contoh daftar password lemah/bocor yang ditolak atau ditantang sistem.
    WEAK_OR_BREACHED = {h("budi123"), h("KucingOren!9")}

    def __init__(self):
        self.users = {
            "budi@gmail.com": h("budi123"),
            "sari@gmail.com": h("KucingOren!9"),
            "agus@gmail.com": h("agus2024"),
        }
        self.fails = {}
        self.accounts_created = 0

    def login(self, email, password, ip="1.2.3.4", mfa_code=None):
        key = (email, ip)
        if self.fails.get(key, 0) >= self.MAX_FAILS:
            return "DIBLOKIR: terlalu banyak percobaan"

        pw_hash = h(password)
        ok = email in self.users and self.users[email] == pw_hash
        if not ok:
            self.fails[key] = self.fails.get(key, 0) + 1
            return "Email atau password salah"

        # Password benar belum cukup: perangkat baru / password bocor / MFA.
        if pw_hash in self.WEAK_OR_BREACHED and mfa_code != "123456":
            return "DITANTANG: password lemah/bocor, wajib MFA + ganti password"
        if mfa_code != "123456":
            return "DITANTANG: wajib kode MFA"
        self.fails[key] = 0
        return "OK"

    def signup(self, email, device_accounts=0):
        req = dict(email=email, has_mx=True, domain_age_days=3000,
                   vpn_or_datacenter_ip=False,
                   accounts_on_device=device_accounts,
                   signups_this_hour_ip=self.accounts_created + 1)
        decision, score, _ = assess(req, strict=True)
        if decision == "DITOLAK":
            return f"DITOLAK skor risiko {score}"
        self.accounts_created += 1
        self.users[email] = h("password123")
        return "OK"


def main():
    print("WEB LAB SEKETAT KASUS TEMP-MAIL")
    print("Lapisan: pesan umum, rate limit, cek password bocor, MFA, anti-temp-mail")
    print()

    svc = StrictLogin()
    print("1. Enumerasi akun")
    print("   email terdaftar   ->", svc.login("budi@gmail.com", "tebakan"))
    print("   email tidak ada   ->", svc.login("tidakada@gmail.com", "tebakan"))
    print("   hasil: penyerang tidak tahu akun mana yang ada")
    print()

    svc = StrictLogin()
    print("2. Brute force password lemah")
    for i, pw in enumerate(["123456", "password", "budi123"], 1):
        print(f"   percobaan {i} ->", svc.login("budi@gmail.com", pw))
    print("   hasil: password ketemu pun tidak langsung masuk, kena MFA/ganti password")
    print()

    svc = StrictLogin()
    print("2b. Brute force terus-terusan")
    for i in range(1, 8):
        print(f"   percobaan {i} ->", svc.login("agus@gmail.com", f"tebakan{i}"))
    print("   hasil: dikunci setelah batas percobaan")
    print()

    svc = StrictLogin()
    print("3. Credential stuffing password bocoran")
    print("   sari@gmail.com ->", svc.login("sari@gmail.com", "KucingOren!9"))
    print("   hasil: password benar, tapi berhenti di MFA")
    print()

    svc = StrictLogin()
    created = 0
    for i in range(10):
        r = svc.signup(f"temp{i}@tempmail.com", device_accounts=created)
        if r == "OK":
            created += 1
    print("4. Banjir temp mail")
    print(f"   hasil: {created} dari 10 akun berhasil dibuat")
    print()
    print("Kesimpulan: serangan login biasa tertahan berlapis.")
    print("Sisa risiko terbesar bukan menebak password, melainkan phishing,")
    print("malware di HP pengguna, atau celah lain di aplikasi.")


if __name__ == "__main__":
    main()
