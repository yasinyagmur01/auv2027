#!/usr/bin/env bash
# =====================================================================
# SAHA GIRISI — kontrol PC'sinden `saha` yazinca calisan ilk sey.
# Once BASLAT & DOGRULA, sonra istenirse menu.
# =====================================================================
SAHA="$HOME/auv2027/tools/saha"

bash "$SAHA/saha_baslat.sh" "$@"
DURUM=$?

echo
if [ "$DURUM" = "0" ]; then
  echo "Sistem hazir. Menu icin Enter, cikmak icin q."
else
  echo "Sorun var (yukaridaki listeye bak). Menu icin Enter, cikmak icin q."
fi
read -rp "> " c || exit "$DURUM"
c="${c%$'\r'}"          # Windows'tan boru ile gelen CR'yi at
case "$c" in
  q|Q) exit "$DURUM" ;;
esac
exec bash "$SAHA/saha_menu.sh"
