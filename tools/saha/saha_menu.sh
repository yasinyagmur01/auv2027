#!/usr/bin/env bash
# =====================================================================
# SAHA MENUSU (2027) — Jetson'da calisir, kontrol PC'sinden `saha` ile acilir.
# Secim yap -> rapor -> Enter -> menuye don.
#
# Hicbir secim ARM ETMEZ ve gorev baslatmaz. 0 ve 6 servis/dugum baslatir,
# 7 durdurur. Geri kalan her sey SALT OKUNUR.
# =====================================================================
DEPO="$HOME/auv2027"
SAHA="$DEPO/tools/saha"
WS="$DEPO/ros2_ws"

ros_ile() {
  ( cd "$WS" && . /opt/ros/humble/setup.bash >/dev/null 2>&1 \
    && . install/setup.bash >/dev/null 2>&1 && eval "$*" )
}

while true; do
  clear 2>/dev/null
  echo "==================================================="
  echo "            AUV 2027  SAHA  KONTROL"
  echo "==================================================="
  echo "   0) BASLAT & DOGRULA      (tupten sonra ilk is)"
  echo "   1) Haberlesme kontrolu   (ag + FC + router + telemetri)"
  echo "   2) Hazirlik hukmu        (yetenekler + emniyet + gorev)"
  echo "   3) Yetenekler            (hangi sensor var, yoksa neden)"
  echo "   4) Gorev on kosullari    (hangi gorev baslayabilir)"
  echo "   5) Canli durum           (topic akisi)"
  echo "   6) Yigini baslat"
  echo "   7) Yigini durdur"
  echo "   8) Jetson kabugu"
  echo "   q) Cikis"
  echo "==================================================="
  read -rp "Secim: " sec || exit 0
  echo
  case "$sec" in
    0) bash "$SAHA/saha_baslat.sh" ;;
    1) bash "$SAHA/saha_baslat.sh" --onarma-yok 2>&1 | sed -n '/A) Ag/,/E) ROS/p' ;;
    2) ros_ile "timeout 60 ros2 run auv_bringup hazirlik" ;;
    3) ros_ile "timeout 15 ros2 topic echo --once /auv/capabilities" ;;
    4) ros_ile "timeout 20 ros2 service call /auv/mission/check std_srvs/srv/Trigger" ;;
    5) echo ">> Ctrl+C ile menuye don"
       ros_ile "timeout 30 ros2 topic echo /auv/mission/state" ;;
    6) bash "$SAHA/yigin.sh" baslat ;;
    7) bash "$SAHA/yigin.sh" durdur ;;
    8) echo ">> Jetson kabugu — menuye donmek icin 'exit' yaz."; bash ;;
    q|Q|"") echo "Cikiliyor..."; exit 0 ;;
    *) echo "Gecersiz secim: $sec" ;;
  esac
  echo
  read -rp "Enter ile menuye don..." _ || exit 0
done
