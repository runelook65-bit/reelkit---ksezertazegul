#!/usr/bin/env bash
# Tek komutla kurulum: ./setup.sh   (Linux/Debian-benzeri; sudo gerekebilir)
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
command -v ffmpeg >/dev/null || { echo "ffmpeg kuruluyor"; (apt-get update -qq && apt-get install -y -qq ffmpeg) || echo "!! ffmpeg'i elle kurun"; }
command -v node   >/dev/null || { echo "!! node (>=18) gerekli"; exit 1; }
[ -d "$KIT/.venv" ] || python3 -m venv "$KIT/.venv"
"$KIT/.venv/bin/pip" install -q -U pip
"$KIT/.venv/bin/pip" install -q -r "$KIT/requirements.txt"
npm ls -g playwright >/dev/null 2>&1 || npm i -g playwright
mkdir -p "$KIT/models"
M="$KIT/models/RealESRGAN_x4plus.pth"
[ -s "$M" ] || curl -L -o "$M" https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth
echo "tamam. Kullanım:  $KIT/.venv/bin/python $KIT/reel.py init <ad>"
