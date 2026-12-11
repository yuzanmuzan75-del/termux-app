#!/usr/bin/env python3
"""Auto Audit Lab: pemindaian aman untuk web MILIK SENDIRI / target berizin.

Klik/jalankan, script memeriksa permukaan web dan melaporkan temuan + celah
beserta cara memperbaikinya. Pemeriksaan bersifat jinak (benign):
- tanpa brute force, tanpa credential stuffing, tanpa DoS/flooding
- tanpa eksploitasi/dump data; file sensitif hanya dicek statusnya, isinya
  tidak ditampilkan
- jeda antar-request, jumlah request terbatas

Contoh:
  python3 auto_audit.py https://web-saya.example --authorized
  python3 auto_audit.py http://127.0.0.1:8080 --authorized
"""

import argparse
import ssl
import sys
import time
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone

MARKER = "museaudit12345"
DELAY = 0.4
TIMEOUT = 8

findings = []


def add(severity, title, evidence, fix):
    findings.append((severity, title, evidence, fix))


def fetch(url, headers=None, method="GET"):
    req = urllib.request.Request(url, method=method)
    req.add_header("User-Agent", "MuseTermLab-AutoAudit/1.0 (own-site audit)")
    for k, v in (headers or {}).items():
        req.add_header(k, v)

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **kw):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    time.sleep(DELAY)
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            body = r.read(200_000).decode("utf-8", "replace")
            return r.status, dict(r.headers), body
    except urllib.error.HTTPError as e:
        body = e.read(200_000).decode("utf-8", "replace")
        return e.code, dict(e.headers), body
    except Exception as e:
        return None, {}, f"{type(e).__name__}: {e}"


def check_headers(status, headers, base):
    h = {k.lower(): v for k, v in headers.items()}
    if base.startswith("https://") and "strict-transport-security" not in h:
        add("SEDANG", "Header HSTS tidak ada",
            "strict-transport-security kosong",
            "Tambahkan Strict-Transport-Security di server HTTPS.")
    if "content-security-policy" not in h:
        add("SEDANG", "Header CSP tidak ada",
            "content-security-policy kosong",
            "Tambahkan Content-Security-Policy untuk membatasi script asing.")
    if h.get("x-content-type-options", "").lower() != "nosniff":
        add("RENDAH", "X-Content-Type-Options bukan nosniff",
            h.get("x-content-type-options", "kosong"),
            "Set X-Content-Type-Options: nosniff.")
    if "x-frame-options" not in h and "frame-ancestors" not in h.get("content-security-policy", ""):
        add("RENDAH", "Proteksi clickjacking tidak ada",
            "x-frame-options dan frame-ancestors kosong",
            "Set X-Frame-Options: DENY/SAMEORIGIN atau CSP frame-ancestors.")
    if "server" in h:
        add("INFO", "Banner server terlihat", h["server"],
            "Sembunyikan versi server bila memungkinkan.")


def check_cookies(headers):
    raw = headers.get("Set-Cookie", "")
    if not raw:
        return
    low = raw.lower()
    missing = [f for f in ("secure", "httponly", "samesite") if f not in low]
    if missing:
        add("SEDANG", "Cookie kurang flag aman",
            "flag hilang: " + ", ".join(missing),
            "Set cookie sesi dengan Secure; HttpOnly; SameSite=Lax/Strict.")


def check_tls(base):
    if not base.startswith("https://"):
        add("TINGGI", "Web tidak memakai HTTPS", base,
            "Pasang sertifikat TLS dan paksa redirect ke HTTPS.")
        return
    host = urllib.parse.urlparse(base).hostname
    try:
        ctx = ssl.create_default_context()
        with ctx.wrap_socket(__import__("socket").create_connection((host, 443), timeout=TIMEOUT),
                             server_hostname=host) as s:
            cert = s.getpeercert()
        exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days = (exp - datetime.now(timezone.utc)).days
        if days < 21:
            add("SEDANG", "Sertifikat TLS hampir kedaluwarsa",
                f"sisa {days} hari", "Perpanjang sertifikat TLS.")
    except Exception as e:
        add("SEDANG", "Pemeriksaan TLS gagal", str(e),
            "Periksa sertifikat dan konfigurasi TLS server.")


def check_exposed(base):
    # Baseline: bila path acak pun 200, server catch-all/SPA dan cek file
    # terekspos berbasis status tidak bisa dipercaya.
    baseline, _, _ = fetch(base + "/muse-audit-tidak-ada-12345")
    catch_all = baseline == 200
    if catch_all:
        add("INFO", "Server menjawab 200 untuk path tidak ada (catch-all)",
            "cek file terekspos diturunkan jadi indikasi lemah",
            "Konfirmasi manual file sensitif benar-benar bisa diakses.")
    for path, sev, title in [
        ("/.git/HEAD", "TINGGI", "Folder .git terekspos"),
        ("/.env", "TINGGI", "File .env terekspos"),
        ("/backup.zip", "SEDANG", "File backup terekspos"),
        ("/robots.txt", "INFO", "robots.txt ditemukan"),
    ]:
        status, _, _ = fetch(base + path)
        if status == 200:
            if catch_all and sev != "INFO":
                sev = "INFO"
                title += " (indikasi lemah, server catch-all)"
            fix = ("Blokir akses publik ke file ini di server."
                   if sev != "INFO" else "Pastikan tidak membocorkan path sensitif.")
            add(sev, title, f"{path} -> HTTP 200 (isi tidak ditampilkan)", fix)


def check_reflection(base):
    sep = "&" if "?" in base else "?"
    url = f"{base}{sep}q=%3C{MARKER}%3E"
    status, _, body = fetch(url)
    if status and f"<{MARKER}>" in body:
        add("TINGGI", "Input dipantulkan tanpa encoding (indikasi XSS)",
            f"marker <{MARKER}> muncul apa adanya di respon",
            "Encode output HTML dan tambahkan CSP. Uji manual untuk konfirmasi.")
    elif status and MARKER in body:
        add("INFO", "Input dipantulkan ter-encode",
            "marker muncul dalam bentuk aman",
            "Tetap pertahankan output encoding.")


def check_open_redirect(base):
    for param in ("next", "url", "redirect"):
        url = f"{base}?{param}=https://example.com/"
        status, headers, _ = fetch(url)
        loc = headers.get("Location", "")
        if status in (301, 302, 303, 307, 308) and "example.com" in loc:
            add("SEDANG", "Indikasi open redirect",
                f"parameter {param} mengarah ke {loc}",
                "Validasi tujuan redirect hanya path internal/daftar putih.")
            return


def check_cors(base):
    status, headers, _ = fetch(base, headers={"Origin": "https://evil.example"})
    acao = headers.get("Access-Control-Allow-Origin", "")
    acac = headers.get("Access-Control-Allow-Credentials", "")
    if acao == "https://evil.example" and acac.lower() == "true":
        add("TINGGI", "CORS memantulkan origin asing dengan credentials",
            f"ACAO={acao}, ACAC={acac}",
            "Batasi CORS hanya origin tepercaya; jangan pantulkan sembarang origin.")
    elif acao == "*":
        add("RENDAH", "CORS terbuka untuk semua origin", "ACAO=*",
            "Batasi bila API membawa data sensitif.")


def check_methods(base):
    status, headers, _ = fetch(base, method="OPTIONS")
    allow = headers.get("Allow", "")
    risky = [m for m in ("PUT", "DELETE", "TRACE") if m in allow.upper()]
    if risky:
        add("RENDAH", "Method HTTP berisiko diizinkan",
            "Allow: " + allow,
            "Nonaktifkan method yang tidak dipakai, terutama TRACE.")


def main():
    ap = argparse.ArgumentParser(description="Auto Audit Lab (web sendiri/berizin saja)")
    ap.add_argument("url")
    ap.add_argument("--authorized", action="store_true",
                    help="saya pemilik web ini / punya izin tertulis untuk menguji")
    args = ap.parse_args()
    if not args.authorized:
        print("Berhenti: tambahkan --authorized hanya bila web ini milikmu")
        print("atau kamu punya izin tertulis dari pemilik/program bounty.")
        return 2
    base = args.url.rstrip("/")
    print(f"Auto Audit Lab -> {base}")
    print("Mode aman: request terbatas, berjeda, tanpa brute force/flooding.\n")
    status, headers, body = fetch(base)
    if status is None:
        print("Web tidak bisa dijangkau:", body)
        return 1
    print(f"Respon awal: HTTP {status}\n")
    check_tls(base)
    check_headers(status, headers, base)
    check_cookies(headers)
    check_exposed(base)
    check_reflection(base)
    check_open_redirect(base)
    check_cors(base)
    check_methods(base)

    order = {"TINGGI": 0, "SEDANG": 1, "RENDAH": 2, "INFO": 3}
    findings.sort(key=lambda f: order[f[0]])
    if not findings:
        print("Tidak ada temuan dari pemeriksaan otomatis ini.")
        print("Catatan: bukan berarti web pasti aman; uji manual tetap perlu.")
        return 0
    print(f"TEMUAN ({len(findings)}):")
    for i, (sev, title, evidence, fix) in enumerate(findings, 1):
        print(f"{i}. [{sev}] {title}")
        print(f"   Bukti : {evidence}")
        print(f"   Tambal: {fix}")
    print("\nSelesai. Temuan indikasi perlu konfirmasi manual sebelum dilaporkan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
