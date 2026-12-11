#!/usr/bin/env python3
"""Lab pertahanan login: simulasi lapisan anti-temp-mail seperti kasus nyata.

Ini lab lokal milik sendiri untuk riset pertahanan. Tidak menghubungi situs
mana pun. Setiap skenario adalah request daftar akun yang dinilai oleh
pipeline risiko, lalu diputuskan: DITERIMA, TANTANGAN (verifikasi ekstra),
atau DITOLAK dengan pesan seperti situs aslinya.
"""

DISPOSABLE_DOMAINS = {
    "tempmail.com", "temp-mail.org", "guerrillamail.com", "10minutemail.com",
    "mailinator.com", "yopmail.com", "throwawaymail.com", "fakeinbox.com",
    "sharklasers.com", "getnada.com", "maildrop.cc", "dispostable.com",
}

BLOCK_MSG = "We couldn't complete sign-in from this device or network. " \
            "Try another sign-in method or contact support."


def assess(req, strict=True):
    """Nilai satu request daftar akun. Kembalikan (keputusan, skor, alasan)."""
    score = 0
    reasons = []
    domain = req["email"].split("@")[-1].lower()

    if strict and domain in DISPOSABLE_DOMAINS:
        score += 100
        reasons.append("domain temp mail dikenal (+100)")
    if not req["has_mx"]:
        score += 100
        reasons.append("domain tanpa MX, mailbox tidak nyata (+100)")
    if req["domain_age_days"] < 30:
        score += 20
        reasons.append("domain baru <30 hari, reputasi rendah (+20)")
    if req["vpn_or_datacenter_ip"]:
        score += 40
        reasons.append("IP VPN/datacenter, reputasi jaringan buruk (+40)")
    if req["accounts_on_device"] >= 3:
        score += 50
        reasons.append("perangkat sama sudah punya >=3 akun (+50)")
    if req["signups_this_hour_ip"] > 5:
        score += 40
        reasons.append("daftar terlalu cepat dari IP sama (+40)")

    if score >= 70:
        return "DITOLAK", score, reasons
    if score >= 40:
        return "TANTANGAN", score, reasons
    return "DITERIMA", score, reasons


SCENARIOS = [
    ("1. Gmail biasa, HP & jaringan bersih (kasus Google kamu)",
     dict(email="user@gmail.com", has_mx=True, domain_age_days=9000,
          vpn_or_datacenter_ip=False, accounts_on_device=0,
          signups_this_hour_ip=1), True),
    ("2. Temp mail di situs ketat (kasus kamu sekarang)",
     dict(email="abc123@tempmail.com", has_mx=True, domain_age_days=3000,
          vpn_or_datacenter_ip=False, accounts_on_device=0,
          signups_this_hour_ip=1), True),
    ("3. Temp mail di situs longgar (situs AI lain)",
     dict(email="abc123@tempmail.com", has_mx=True, domain_age_days=3000,
          vpn_or_datacenter_ip=False, accounts_on_device=0,
          signups_this_hour_ip=1), False),
    ("4. Domain sendiri baru, satu akun pribadi",
     dict(email="aku@domainku.id", has_mx=True, domain_age_days=5,
          vpn_or_datacenter_ip=False, accounts_on_device=0,
          signups_this_hour_ip=1), True),
    ("5. Domain sendiri, akun ke-5 sehari, HP & IP sama",
     dict(email="akun5@domainku.id", has_mx=True, domain_age_days=5,
          vpn_or_datacenter_ip=False, accounts_on_device=4,
          signups_this_hour_ip=5), True),
    ("6. Email biasa tapi lewat VPN + perangkat sudah banyak akun",
     dict(email="user2@outlook.com", has_mx=True, domain_age_days=9000,
          vpn_or_datacenter_ip=True, accounts_on_device=3,
          signups_this_hour_ip=2), True),
]


def main():
    for title, req, strict in SCENARIOS:
        decision, score, reasons = assess(req, strict=strict)
        print(f"{title}")
        print(f"  email={req['email']}  mode={'ketat' if strict else 'longgar'}")
        print(f"  -> {decision} (skor risiko {score})")
        for r in reasons:
            print(f"     - {r}")
        if decision == "DITOLAK":
            print(f"     pesan ke pengguna: \"{BLOCK_MSG}\"")
        print()


if __name__ == "__main__":
    main()
