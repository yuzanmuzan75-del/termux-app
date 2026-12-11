#!/usr/bin/env python3
"""Lab lokal: web dummy dengan verifikasi bocor, diserang, lalu ditambal.

Semua data karangan dan hanya simulasi di komputer/HP sendiri.
Tidak menghubungi web mana pun. Tujuannya belajar mengenali bagian
yang bocor dan cara menambalnya.
"""


class WebRentan:
    """Web dummy yang verifikasinya bocor di beberapa titik."""

    def __init__(self):
        self.users = {
            1: {"email": "budi@lab.local", "saldo": 50000, "verified": False},
            2: {"email": "sari@lab.local", "saldo": 75000, "verified": False},
        }
        self.otp = {}

    def minta_otp(self, user_id):
        kode = "123456"  # bocor 1: OTP tetap/mudah ditebak
        self.otp[user_id] = kode
        # bocor 2: OTP ikut dikirim di respon API
        return {"status": "otp terkirim", "debug_otp": kode}

    def verifikasi(self, user_id, kode=None, verified_dari_client=None):
        # bocor 3: server percaya flag verified dari client
        if verified_dari_client is True:
            self.users[user_id]["verified"] = True
            return {"status": "terverifikasi"}
        if kode == self.otp.get(user_id):
            self.users[user_id]["verified"] = True
            return {"status": "terverifikasi"}
        return {"status": "kode salah"}

    def profil(self, user_id, peminta_id):
        # bocor 4: tidak cek pemilik data (IDOR)
        return self.users.get(user_id, {"error": "tidak ada"})


class WebDitambal:
    """Versi tambalan: OTP acak, tidak bocor, verifikasi di server."""

    def __init__(self):
        import secrets
        self._secrets = secrets
        self.users = {
            1: {"email": "budi@lab.local", "saldo": 50000, "verified": False},
            2: {"email": "sari@lab.local", "saldo": 75000, "verified": False},
        }
        self.otp = {}
        self.gagal = {}

    def minta_otp(self, user_id):
        kode = f"{self._secrets.randbelow(1000000):06d}"
        self.otp[user_id] = kode  # di dunia nyata: simpan hash + kedaluwarsa
        return {"status": "otp terkirim"}  # OTP tidak pernah di respon

    def verifikasi(self, user_id, kode=None, verified_dari_client=None):
        # flag dari client diabaikan total
        if self.gagal.get(user_id, 0) >= 5:
            return {"status": "terlalu banyak percobaan"}
        if kode is not None and kode == self.otp.get(user_id):
            self.users[user_id]["verified"] = True
            self.otp.pop(user_id, None)
            return {"status": "terverifikasi"}
        self.gagal[user_id] = self.gagal.get(user_id, 0) + 1
        return {"status": "kode salah"}

    def profil(self, user_id, peminta_id):
        if user_id != peminta_id:
            return {"error": "tidak diizinkan"}
        return self.users.get(user_id, {"error": "tidak ada"})


def serangan(web, nama):
    print(f"--- Serangan ke {nama} ---")
    hasil = []

    respon = web.minta_otp(1)
    if "debug_otp" in respon:
        hasil.append(("OTP bocor di respon API", respon["debug_otp"]))
        r = web.verifikasi(1, kode=respon["debug_otp"])
        hasil.append(("Verifikasi lolos pakai OTP bocor", r["status"]))
    else:
        hasil.append(("OTP bocor di respon API", "tidak bocor"))

    r = web.verifikasi(2, verified_dari_client=True)
    hasil.append(("Flag verified dari client dipercaya", r["status"]))

    data = web.profil(2, peminta_id=1)
    if "saldo" in data:
        hasil.append(("IDOR: data user lain terbaca", f"saldo user 2 = {data['saldo']}"))
    else:
        hasil.append(("IDOR: data user lain terbaca", "ditolak"))

    for judul, bukti in hasil:
        print(f"  {judul}: {bukti}")
    print()
    return hasil


def main():
    print("LAB VERIFIKASI BOCOR (dummy lokal)\n")
    print("FASE 1: PENYERANGAN")
    serangan(WebRentan(), "web rentan")
    print("Bagian yang bocor:")
    print("  1. OTP tetap 123456 dan ikut terkirim di respon API (debug_otp).")
    print("  2. Server percaya flag verified=true dari client.")
    print("  3. Endpoint profil tidak cek pemilik, ID diganti data orang terbaca.")
    print()
    print("FASE 2: PENAMBALAN")
    print("  1. OTP acak, disimpan hash, ada kedaluwarsa, tidak pernah di respon.")
    print("  2. Verifikasi hanya di server, flag client diabaikan, batas 5x gagal.")
    print("  3. Profil hanya boleh dibuka pemiliknya.")
    print()
    print("FASE 3: SERANGAN YANG SAMA KE WEB DITAMBAL")
    serangan(WebDitambal(), "web ditambal")
    print("Kesimpulan: verifikasi yang benar tidak pernah percaya client,")
    print("dan rahasia seperti OTP tidak boleh muncul di respon.")


if __name__ == "__main__":
    main()
