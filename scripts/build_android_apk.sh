#!/usr/bin/env bash
# Script de génération du projet Android natif (APK via Capacitor) — Section 31
set -euo pipefail

cd "$(dirname "$0")/../frontend"
echo "1. Build production PWA..."
npm run build

echo "2. Installation Capacitor (si absent)..."
if [[ ! -d node_modules/@capacitor/core ]]; then
  npm install --no-audit --no-fund @capacitor/core @capacitor/cli @capacitor/android
fi

if [[ ! -d android ]]; then
  npx cap add android
fi

echo "3. Synchronisation des assets web vers Android..."
npx cap sync android

echo "PROJET_ANDROID_PRET: ouvrez frontend/android dans Android Studio ou lancez ./gradlew assembleDebug dans frontend/android."

