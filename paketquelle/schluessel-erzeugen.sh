#!/usr/bin/env bash
# 🔑 N8-Paketquelle – Signierschlüssel einmalig erzeugen und als GitHub-Secret hinterlegen.
#
#   bash paketquelle/schluessel-erzeugen.sh
#
# Erzeugt einen eigenen GnuPG-Schlüssel (RSA 4096, ohne Passwort, nur zum Signieren) in einem eigenen Ordner, damit der
# persönliche Schlüsselbund unberührt bleibt. Ist die GitHub-Kommandozeile (gh) angemeldet, landet der private Schlüssel
# direkt als Secret N8_REPO_GPG_KEY im Repo – sonst zeigt das Skript, was wohin kopiert werden muss.
# Den Ordner ~/.n8-paketquelle (privater Schlüssel + Widerrufszertifikat) sicher aufbewahren, z. B. auf einem USB-Stick.
set -euo pipefail
REPO="${N8_REPO:-dhartmann1979/adn-frn-server}"
DIR="${N8_KEY_DIR:-$HOME/.n8-paketquelle}"
export GNUPGHOME="$DIR/gnupg"
if [ -d "$GNUPGHOME" ] && gpg --list-secret-keys --with-colons 2>/dev/null | grep -q '^sec'; then
  echo "Es gibt schon einen Schlüssel in $GNUPGHOME – der wird verwendet."
else
  mkdir -p "$GNUPGHOME"; chmod 700 "$DIR" "$GNUPGHOME"
  gpg --batch --pinentry-mode loopback --passphrase '' \
      --quick-gen-key "N8-Paketquelle (Die N8schicht) <pakete@auf-der-nachtschicht.de>" rsa4096 sign 10y
fi
FPR=$(gpg --with-colons --list-secret-keys | awk -F: '/^fpr/{print $10; exit}')
gpg --armor --export-secret-keys "$FPR" > "$DIR/privat.asc"; chmod 600 "$DIR/privat.asc"
gpg --armor --export "$FPR" > "$DIR/n8schicht.asc"
cp "$GNUPGHOME/openpgp-revocs.d/$FPR.rev" "$DIR/widerruf.rev" 2>/dev/null || true
echo
echo "Fingerabdruck: $FPR"
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  gh secret set N8_REPO_GPG_KEY -R "$REPO" < "$DIR/privat.asc"
  echo "✓ Secret N8_REPO_GPG_KEY in $REPO gesetzt."
else
  echo "gh ist nicht angemeldet – bitte von Hand:"
  echo "  1. https://github.com/$REPO/settings/secrets/actions/new öffnen"
  echo "  2. Name: N8_REPO_GPG_KEY"
  echo "  3. Wert: den kompletten Inhalt von $DIR/privat.asc einfügen (inkl. BEGIN/END-Zeilen)"
fi
echo
echo "Danach: https://github.com/$REPO/settings/pages → Source „GitHub Actions“,"
echo "dann unter Actions → „N8-Paketquelle“ → Run workflow."
echo "Den Ordner $DIR sicher aufbewahren und $DIR/privat.asc nirgends sonst ablegen."
