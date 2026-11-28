#!/usr/bin/env bash
# ==============================================================================
# AGROSMART AI — Script de sauvegarde chiffrée et vérification de restauration (Section 39)
# Usage dev/test SQLite :
#   ./scripts/backup_and_restore.sh --mode sqlite --db /chemin/base.db --media /chemin/media --out /tmp/backups
# Usage prod PostgreSQL :
#   DATABASE_URL="postgresql://..." BACKUP_PASSPHRASE="..." ./scripts/backup_and_restore.sh --mode postgres --media /app/local_media_storage --out /var/backups/agrosmart
# ==============================================================================
set -euo pipefail

MODE="sqlite"
DB_PATH=""
MEDIA_DIR=""
OUT_DIR="/tmp/agrosmart_backups"
VERIFY_RESTORE="true"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --mode) MODE="$2"; shift 2 ;;
    --db) DB_PATH="$2"; shift 2 ;;
    --media) MEDIA_DIR="$2"; shift 2 ;;
    --out) OUT_DIR="$2"; shift 2 ;;
    --no-verify) VERIFY_RESTORE="false"; shift ;;
    *) echo "Option inconnue : $1" >&2; exit 2 ;;
  esac
done

if [[ -z "${BACKUP_PASSPHRASE:-}" ]]; then
  echo "ERREUR : définir BACKUP_PASSPHRASE dans l'environnement (ne jamais écrire dans le script)." >&2
  exit 1
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT_DIR"
WORK_DIR="$(mktemp -d)"
trap 'rm -rf "$WORK_DIR"' EXIT

ARCHIVE_RAW="$WORK_DIR/agrosmart_backup_${STAMP}.tar.gz"
ARCHIVE_ENC="$OUT_DIR/agrosmart_backup_${STAMP}.tar.gz.enc"
MANIFEST="$WORK_DIR/manifest.txt"

echo "timestamp_utc=$STAMP" > "$MANIFEST"
echo "mode=$MODE" >> "$MANIFEST"

if [[ "$MODE" == "sqlite" ]]; then
  if [[ -z "$DB_PATH" || ! -f "$DB_PATH" ]]; then
    echo "ERREUR : fichier SQLite introuvable (--db)." >&2
    exit 1
  fi
  python3 - "$DB_PATH" "$WORK_DIR/db.sqlite3" <<'PY'
import sqlite3, sys
src = sqlite3.connect(sys.argv[1])
dst = sqlite3.connect(sys.argv[2])
with dst:
    src.backup(dst)
dst.close()
src.close()
PY
elif [[ "$MODE" == "postgres" ]]; then
  if [[ -z "${DATABASE_URL:-}" ]]; then
    echo "ERREUR : DATABASE_URL requis en mode postgres." >&2
    exit 1
  fi
  pg_dump "$DATABASE_URL" > "$WORK_DIR/db.sql"
else
  echo "ERREUR : mode non supporté ($MODE). Utiliser sqlite ou postgres." >&2
  exit 1
fi

if [[ -n "$MEDIA_DIR" && -d "$MEDIA_DIR" ]]; then
  cp -a "$MEDIA_DIR" "$WORK_DIR/media"
else
  mkdir -p "$WORK_DIR/media"
fi

tar -czf "$ARCHIVE_RAW" -C "$WORK_DIR" .

# Chiffrement AES-256-CBC PBKDF2 (OpenSSL standard sur Ubuntu)
openssl enc -aes-256-cbc -pbkdf2 -iter 100000 -salt \
  -in "$ARCHIVE_RAW" -out "$ARCHIVE_ENC" -pass env:BACKUP_PASSPHRASE

sha256sum "$ARCHIVE_ENC" > "${ARCHIVE_ENC}.sha256"
echo "SAUVEGARDE_CHIFFREE_OK: $ARCHIVE_ENC"

if [[ "$VERIFY_RESTORE" == "true" ]]; then
  RESTORE_DIR="$(mktemp -d)"
  trap 'rm -rf "$WORK_DIR" "$RESTORE_DIR"' EXIT

  sha256sum -c "${ARCHIVE_ENC}.sha256" >/dev/null
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 100000 \
    -in "$ARCHIVE_ENC" -out "$RESTORE_DIR/restored.tar.gz" -pass env:BACKUP_PASSPHRASE
  tar -xzf "$RESTORE_DIR/restored.tar.gz" -C "$RESTORE_DIR"

  if [[ "$MODE" == "sqlite" ]]; then
    python3 - "$RESTORE_DIR/db.sqlite3" <<'PY'
import sqlite3, sys
con = sqlite3.connect(sys.argv[1])
res = con.execute("PRAGMA integrity_check").fetchone()[0]
tables = con.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
users = con.execute("SELECT count(*) FROM users").fetchone()[0]
con.close()
assert res == "ok", f"Integrity check failed: {res}"
assert tables >= 21, f"Expected >=21 tables, got {tables}"
print(f"RESTAURATION_VERIFIEE_OK: integrity={res}, tables={tables}, users={users}")
PY
  else
    test -s "$RESTORE_DIR/db.sql"
    echo "RESTAURATION_SQL_DECHIFFREE_OK: $(wc -l < "$RESTORE_DIR/db.sql") lignes SQL vérifiées"
  fi
fi

