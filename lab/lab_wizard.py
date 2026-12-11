#!/usr/bin/env python3
"""Lab Wizard berurutan: script -> situs lab -> pendaftaran dummy -> serangan
-> kolom pemberitahuan temuan & penambalan -> uji ulang sesudah tambal.

Semua simulasi lokal dengan data karangan. Tidak menghubungi situs mana pun
dan tidak memakai password asli. Tujuannya belajar alur pengujian yang rapi.
"""

import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab_verifikasi_bocor import WebRentan, WebDitambal


def tanya(label, default):
    try:
        jawab = input(f"{label} [{default}]: ").strip()
    except EOFError:
        jawab = ""
    return jawab or default


def panel(temuan):
    print("\n=== KOLOM PEMBERITAHUAN: TEMUAN & PENAMBALAN ===")
    for i, (titik, bukti, bocor, tambal) in enumerate(temuan, 1):
        print(f"{i}. Titik serangan : {titik}")
        print(f"   Bukti          : {bukti}")
        print(f"   Bocornya di    : {bocor}")
        print(f"   Penambalannya  : {tambal}")


def main():
    print("LAB WIZARD BERURUTAN\n")

    print("LANGKAH 1: Pilih script")
    print("  1. Verifikasi bocor (OTP, flag client, IDOR)")
    pilihan = tanya("Pilihan", "1")
    print(f"  -> Script terpilih: {pilihan} (Verifikasi bocor)\n")

    print("LANGKAH 2: Masukkan situs lab")
    situs = tanya("Nama situs lab", "webku.lab.local")
    print(f"  -> Situs lab: {situs} (simulasi lokal, bukan situs asli)\n")

    print("LANGKAH 3: Masukkan pendaftaran dummy")
    print("  Jangan pakai email/password asli. Ini data karangan.")
    nama = tanya("Nama dummy", "Budi")
    email = tanya("Email dummy", "budi@lab.local")
    print(f"  -> Terdaftar dummy: {nama} <{email}>\n")

    print("LANGKAH 4: Script menyerang web lab rentan")
    web = WebRentan()
    temuan = []

    respon = web.minta_otp(1)
    if "debug_otp" in respon:
        r = web.verifikasi(1, kode=respon["debug_otp"])
        temuan.append((
            "Minta OTP lalu baca respon API",
            f"debug_otp={respon['debug_otp']}, verifikasi: {r['status']}",
            "Respon API endpoint minta OTP",
            "OTP acak + hash + kedaluwarsa, jangan pernah kirim OTP di respon",
        ))

    r = web.verifikasi(2, verified_dari_client=True)
    temuan.append((
        "Kirim flag verified=true dari client",
        f"verifikasi: {r['status']}",
        "Endpoint verifikasi percaya data client",
        "Verifikasi hanya di server, abaikan flag client, batas 5x gagal",
    ))

    data = web.profil(2, peminta_id=1)
    if "saldo" in data:
        temuan.append((
            "Ganti ID user di endpoint profil (IDOR)",
            f"saldo user lain terbaca: {data['saldo']}",
            "Endpoint profil tidak cek pemilik data",
            "Cek kepemilikan: profil hanya untuk pemiliknya",
        ))

    panel(temuan)

    print("\nLANGKAH 5: Uji ulang sesudah penambalan")
    web2 = WebDitambal()
    respon2 = web2.minta_otp(1)
    print(f"  OTP bocor di respon : {'ya' if 'debug_otp' in respon2 else 'tidak'}")
    print(f"  Flag client         : {web2.verifikasi(2, verified_dari_client=True)['status']}")
    data2 = web2.profil(2, peminta_id=1)
    print(f"  IDOR data user lain : {'terbaca' if 'saldo' in data2 else 'ditolak'}")
    print("\nSelesai. Hasil akurat karena titik bocor dan tambalannya berpasangan:")
    print("setiap temuan diuji ulang dengan serangan yang sama sesudah ditambal.")


if __name__ == "__main__":
    main()
