#!/usr/bin/env bash
# Muse Term Lab - setup tools + lab pertahanan (sekali jalan, bisa diulang).
# Jalankan di dalam Muse Term Lab / Termux:
#   bash setup-lab.sh
# Aman diulang (idempotent): paket yang sudah terpasang dilewati pkg,
# file lab ditimpa versi terbaru dari repo kita.
set -u

REPO_RAW="https://raw.githubusercontent.com/yuzanmuzan75-del/termux-app/master"
LAB_DIR="$HOME/lab"
PACKAGES="curl wget python jq git openssh dnsutils nano zip unzip netcat-openbsd"
LAB_FILES="lab.py lab_attack_patch.py lab_strict_web.py lab_billing.py auto_audit.py"

say()  { printf '\n==> %s\n' "$1"; }
fail() { printf '\n[GAGAL] %s\n' "$1" >&2; exit 1; }

# --- Cek lingkungan -------------------------------------------------------
if ! command -v pkg >/dev/null 2>&1; then
  fail "Perintah 'pkg' tidak ditemukan. Script ini harus dijalankan di dalam Muse Term Lab / Termux, bukan di aplikasi lain."
fi
case "${PREFIX:-}" in
  *com.termux*) : ;;
  *) printf '[PERINGATAN] PREFIX tidak seperti Termux (%s). Lanjut dengan hati-hati.\n' "${PREFIX:-kosong}" ;;
esac

# --- Update daftar paket --------------------------------------------------
say "Memperbarui daftar paket (pkg update)..."
if ! pkg update -y; then
  fail "pkg update gagal. Cek koneksi internet, lalu jalankan lagi: bash setup-lab.sh"
fi

# --- Pasang tools ---------------------------------------------------------
say "Memasang tools: $PACKAGES"
FAILED=""
for p in $PACKAGES; do
  if pkg list-installed "$p" 2>/dev/null | grep -q "^$p/"; then
    printf '  [sudah ada] %s\n' "$p"
  elif pkg install -y "$p"; then
    printf '  [terpasang] %s\n' "$p"
  else
    printf '  [GAGAL] %s\n' "$p" >&2
    FAILED="$FAILED $p"
  fi
done
if [ -n "$FAILED" ]; then
  printf '\n[PERINGATAN] Paket gagal dipasang:%s\n' "$FAILED" >&2
  printf 'Coba lagi nanti dengan: pkg install -y%s\n' "$FAILED" >&2
fi

# --- Siapkan folder lab ---------------------------------------------------
say "Menyiapkan folder lab di $LAB_DIR ..."
mkdir -p "$LAB_DIR" || fail "Tidak bisa membuat folder $LAB_DIR"

SCRIPT_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd || echo "$HOME")"
for f in $LAB_FILES; do
  if [ -f "$SCRIPT_DIR/lab/$f" ]; then
    cp "$SCRIPT_DIR/lab/$f" "$LAB_DIR/$f" || fail "Gagal menyalin $f ke $LAB_DIR"
    printf '  [salin lokal] %s\n' "$f"
  elif command -v curl >/dev/null 2>&1; then
    if curl -fsSL "$REPO_RAW/lab/$f" -o "$LAB_DIR/$f"; then
      printf '  [unduh] %s\n' "$f"
    else
      fail "Gagal mengunduh $f dari $REPO_RAW/lab/$f - cek internet lalu ulangi."
    fi
  else
    fail "curl belum terpasang dan file lokal lab/$f tidak ada. Pasang curl dulu: pkg install -y curl"
  fi
  chmod +x "$LAB_DIR/$f" 2>/dev/null || true
done

# --- Cek versi tools ------------------------------------------------------
say "Versi tools yang terpasang:"
for cmd in curl wget python3 jq git ssh dig nano zip unzip nc; do
  if command -v "$cmd" >/dev/null 2>&1; then
    ver="$("$cmd" --version 2>&1 | head -n 1)"
    [ -n "$ver" ] || ver="$("$cmd" -V 2>&1 | head -n 1)"
    printf '  %-8s %s\n' "$cmd" "$ver"
  else
    printf '  %-8s TIDAK ADA\n' "$cmd"
  fi
done

# --- Tes lab --------------------------------------------------------------
say "Tes lab pertahanan (simulasi lokal, dummy, tidak menghubungi situs mana pun)..."
if command -v python3 >/dev/null 2>&1; then
  if python3 "$LAB_DIR/lab.py" >/dev/null 2>&1; then
    printf '  [OK] lab.py jalan\n'
  else
    fail "lab.py gagal jalan. Lihat errornya: python3 $LAB_DIR/lab.py"
  fi
else
  fail "python3 tidak ada, lab tidak bisa jalan. Pasang: pkg install -y python"
fi

# --- Selesai --------------------------------------------------------------
cat <<EOF

============================================================
SELESAI. Muse Term Lab siap dipakai.

Langkah berikutnya:
  1. Jalankan lab pertahanan:
       cd ~/lab
       python3 lab.py
       python3 lab_attack_patch.py
       python3 lab_strict_web.py
       python3 lab_billing.py
  2. Audit otomatis web sendiri (satu perintah, temuan langsung tampil):
       python3 ~/lab/auto_audit.py https://web-sendiri --authorized
  3. Tes request manual (target milik sendiri / diizinkan saja):
       curl -I https://example.com
       dig example.com
  4. Akses penyimpanan HP (opsional, sekali saja):
       termux-setup-storage

Aturan main: tools ini untuk lab sendiri dan target yang memang
diizinkan (program bounty). Bukan untuk brute force, credential
stuffing, bypass temp-mail, atau bypass kuota operator.
============================================================
EOF

if [ -n "$FAILED" ]; then
  printf '\nCatatan: masih ada paket gagal:%s - ulangi script ini setelah internet stabil.\n' "$FAILED" >&2
  exit 2
fi
exit 0
