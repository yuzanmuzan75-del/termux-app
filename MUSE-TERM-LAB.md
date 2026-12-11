# Muse Term Lab

Fork pribadi dari [termux/termux-app](https://github.com/termux/termux-app)
untuk HP pemilik repo (Galaxy A50, arm64, Android 11, tidak di-root).
Pasangan terminal untuk APK HTTP Lab Tester.

- Package tetap `com.termux` demi kompatibilitas bootstrap/addon.
  Kalau Termux resmi sudah terpasang, uninstall dulu (beda tanda tangan).
- Satu-satunya perubahan kode: label aplikasi "Muse Term Lab"
  (entity `TERMUX_APP_NAME` di `app/src/main/res/values/strings.xml`).
  Kode upstream lain tidak diubah, demi minim bug.
- Build: workflow upstream `debug_build.yml` (push ke master),
  varian `apt-android-7`, APK debug per ABI.

## Setup tools + lab

Di dalam aplikasi, jalankan:

```bash
curl -fsSL https://raw.githubusercontent.com/yuzanmuzan75-del/termux-app/master/setup-lab.sh -o setup-lab.sh
bash setup-lab.sh
```

Script memasang curl, wget, python, jq, git, openssh, dnsutils, nano,
zip/unzip, netcat-openbsd, lalu menyiapkan `~/lab` berisi simulasi
pertahanan login lokal (dummy, offline): `lab.py`,
`lab_attack_patch.py`, `lab_strict_web.py`.

Aturan main: lab sendiri dan target yang diizinkan saja. Bukan untuk
brute force, credential stuffing, bypass temp-mail, atau bypass kuota.
