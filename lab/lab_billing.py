#!/usr/bin/env python3
"""Lab lokal: simulasi billing dummy - bug dulu, tambalan terakhir.

Semua data karangan: akun, saldo, kuota, dan harga contoh saja.
Tidak menghubungi operator, pembayaran, atau sistem billing mana pun.
Tujuannya belajar cara billing bekerja dan bug yang sering terjadi:
tagihan dobel saat transaksi diulang (retry) dan saldo minus.
"""

HARGA_PER_GB = 5000  # rupiah dummy per GB


def rupiah(n):
    return f"Rp{n:,}".replace(",", ".")


class BillingRentan:
    """Versi rentan: tanpa idempotency, tanpa cek saldo."""

    def __init__(self, saldo=50000, kuota_gb=10):
        self.saldo = saldo
        self.kuota_gb = kuota_gb
        self.ledger = []  # catatan transaksi

    def pakai_data(self, tx_id, gb):
        biaya = gb * HARGA_PER_GB
        self.saldo -= biaya
        self.kuota_gb -= gb
        self.ledger.append((tx_id, gb, biaya))
        return f"OK tx={tx_id} pakai {gb}GB biaya {rupiah(biaya)} saldo {rupiah(self.saldo)}"

    def total_invoice(self):
        return sum(biaya for _, _, biaya in self.ledger)


class BillingDitambal:
    """Versi ditambal: idempotency key + cek saldo/kuota dulu."""

    def __init__(self, saldo=50000, kuota_gb=10):
        self.saldo = saldo
        self.kuota_gb = kuota_gb
        self.ledger = []
        self.tx_selesai = set()  # idempotency: tx yang sudah diproses

    def pakai_data(self, tx_id, gb):
        if tx_id in self.tx_selesai:
            return f"DITOLAK tx={tx_id} sudah pernah diproses (anti tagihan dobel)"
        biaya = gb * HARGA_PER_GB
        if biaya > self.saldo:
            return (f"DITOLAK tx={tx_id} saldo tidak cukup: "
                    f"butuh {rupiah(biaya)}, saldo {rupiah(self.saldo)}")
        if gb > self.kuota_gb:
            return (f"DITOLAK tx={tx_id} kuota tidak cukup: "
                    f"minta {gb}GB, sisa {self.kuota_gb}GB")
        self.tx_selesai.add(tx_id)
        self.saldo -= biaya
        self.kuota_gb -= gb
        self.ledger.append((tx_id, gb, biaya))
        return f"OK tx={tx_id} pakai {gb}GB biaya {rupiah(biaya)} saldo {rupiah(self.saldo)}"

    def total_invoice(self):
        return sum(biaya for _, _, biaya in self.ledger)


def jalankan(judul, billing):
    print(judul)
    print(f"  saldo awal {rupiah(billing.saldo)}, kuota {billing.kuota_gb}GB, "
          f"harga {rupiah(HARGA_PER_GB)}/GB")
    # Pemakaian normal
    print(" ", billing.pakai_data("TX-001", 2))
    print(" ", billing.pakai_data("TX-002", 3))
    # Jaringan putus, aplikasi mengulang transaksi yang sama (retry)
    print("  -- retry TX-002 karena jaringan putus --")
    print(" ", billing.pakai_data("TX-002", 3))
    # Pemakaian melebihi saldo
    print("  -- pakai besar melebihi saldo --")
    print(" ", billing.pakai_data("TX-003", 10))
    print(f"  saldo akhir {rupiah(billing.saldo)}, sisa kuota {billing.kuota_gb}GB")
    print(f"  total invoice {rupiah(billing.total_invoice())} "
          f"dari {len(billing.ledger)} transaksi tercatat")
    print()


def main():
    print("=== FASE 1: BILLING RENTAN (bug dulu) ===")
    jalankan("Billing tanpa tambalan:", BillingRentan())
    print("Bug yang kelihatan:")
    print("  1. Retry TX-002 ditagih dua kali (double charge).")
    print("  2. Saldo bisa minus karena tidak ada cek saldo.")
    print("  3. Kuota bisa minus karena tidak ada cek kuota.")
    print()
    print("=== FASE 2: PENAMBALAN ===")
    print("  - Idempotency key: tx_id yang sama hanya diproses sekali.")
    print("  - Cek saldo dan kuota sebelum memotong.")
    print("  - Invoice dihitung dari ledger transaksi yang sah saja.")
    print()
    print("=== FASE 3: KEJADIAN YANG SAMA, SESUDAH TAMBALAN ===")
    jalankan("Billing ditambal:", BillingDitambal())
    print("Catatan jujur: ini simulasi dummy untuk belajar konsep billing")
    print("(saldo, kuota, ledger, invoice, idempotency). Billing operator")
    print("sungguhan jauh lebih rumit dan hanya boleh dites di program resmi")
    print("yang scope-nya memang mencakup billing, dengan akun sendiri.")


if __name__ == "__main__":
    main()
