#!/usr/bin/env bash
# =====================================================================
# gorev.sh — gorevi sorar, baslatir, izler, iptal eder. Jetson'da calisir.
#
#   bash gorev.sh kontrol    on kosul: gorev baslayabilir mi
#   bash gorev.sh basla      ONCE kontrol, sonra ONAY ister, sonra baslatir
#   bash gorev.sh izle       canli adim takibi
#   bash gorev.sh iptal      gorevi iptal eder (DISARM da ister)
#
# `basla` araci ARM ETTIRIR. MOT_SPIN_ARM=0.1 oldugu icin ARM komutunun
# kendisi sekiz iticiyi de %10 gazda dondurur, hicbir cubuga dokunulmadan.
# Bu yuzden elle yazilan bir onay istenir; otomatiklestirilmez.
# =====================================================================
WS="$HOME/auv2027/ros2_ws"
SAHA="$HOME/auv2027/tools/saha"

. /opt/ros/humble/setup.bash >/dev/null 2>&1
cd "$WS" || { echo "HATA: $WS yok"; exit 2; }
. install/setup.bash >/dev/null 2>&1

if [ -t 1 ]; then Y=$'\e[32m'; K=$'\e[31m'; S=$'\e[33m'; N=$'\e[0m'; B=$'\e[1m'
else Y=; K=; S=; N=; B=; fi

yigin_var() { pgrep -f "[m]ission_node" >/dev/null; }

kontrol() {
  if ! yigin_var; then
    echo "${K}Yigin kapali.${N} Once:  saha    (ya da  bash $SAHA/yigin.sh baslat)"
    return 2
  fi
  local c
  c=$(timeout 25 ros2 service call /auv/mission/check std_srvs/srv/Trigger 2>&1)
  echo "$c" | grep -o "message='[^']*'" | sed "s/message='/  /; s/'$//"
  echo "$c" | grep -q "success=True"
}

case "${1:-kontrol}" in
  kontrol)
    if kontrol; then echo "${Y}${B}  GOREV BASLAYABILIR${N}"; exit 0
    else echo "${K}${B}  GOREV BASLAYAMAZ — yukaridaki eksikler giderilmeli${N}"; exit 1; fi
    ;;

  basla)
    if ! kontrol; then
      echo "${K}${B}  GOREV BASLAYAMAZ. Baslatilmadi.${N}"
      echo "  Eksik yetenek zorlanmaz: sensor yokken giden arac nereye gittigini bilmez."
      exit 1
    fi
    echo "${Y}  on kosul gecti${N}"
    echo
    echo "${S}${B}  DIKKAT${N}"
    echo "  Gorev araci ARM EDECEK. MOT_SPIN_ARM=0.1 oldugu icin ARM komutunun"
    echo "  kendisi sekiz iticiyi de %10 gazda dondurur — hicbir cubuga"
    echo "  dokunulmadan, gorevin ilk saniyesinde."
    echo
    echo "  Baslatmadan once:"
    echo "    - Suda kimse araca bir kol boyundan yakin olmasin."
    echo "    - Acil durdurma hazir olsun:  saha dur"
    echo "    - Araci kimse tutmuyor olsun."
    echo
    printf "  Baslatmak icin buyuk harfle BASLA yaz, vazgecmek icin Enter: "
    read -r onay || exit 1
    onay="${onay%$'\r'}"
    if [ "$onay" != "BASLA" ]; then
      echo "  vazgecildi, gorev baslatilmadi."
      exit 1
    fi
    timeout 25 ros2 service call /auv/mission/start std_srvs/srv/Trigger 2>&1 \
      | grep -o "success=[A-Za-z]*\|message='[^']*'" | sed 's/^/  /'
    echo
    echo "  izlemek icin:  saha izle      ·  durdurmak icin:  saha dur"
    ;;

  izle)
    yigin_var || { echo "${K}Yigin kapali.${N}"; exit 2; }
    echo "Ctrl+C ile cik."
    ros2 topic echo /auv/mission/state 2>/dev/null \
      | python3 -u "$SAHA/izle_filtre.py"
    ;;

  iptal)
    yigin_var || { echo "${K}Yigin kapali.${N}"; exit 2; }
    timeout 20 ros2 service call /auv/mission/abort std_srvs/srv/Trigger 2>&1 \
      | grep -o "success=[A-Za-z]*\|message='[^']*'" | sed 's/^/  /'
    echo
    echo "${S}  Iptal DISARM da ister, ama buna guvenme.${N}"
    echo "  Arac hala ARM ise gercek durdurma:  saha dur"
    ;;

  *) echo "kullanim: bash gorev.sh kontrol|basla|izle|iptal"; exit 2 ;;
esac
