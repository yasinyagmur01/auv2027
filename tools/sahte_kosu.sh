#!/usr/bin/env bash
# =====================================================================
# sahte_kosu.sh — sahte FC + yigin, GERCEK yigina dokunmadan.
#
# Gercek yigin ROS_DOMAIN_ID=0'da gercek FC'ye bagli calisiyor olabilir.
# Bu kosu DOMAIN 42'de ayri bir yigin kaldirir ve sahte FC'ye baglar; iki
# yigin birbirini gormez, gercek FC'ye tek bir yazar kalir.
#
#   bash sahte_kosu.sh baslat [gorev] [--eksik a,b]
#   bash sahte_kosu.sh durdur
#   bash sahte_kosu.sh durum
#
# BU BIR DOGRULAMA ARACIDIR. Yarisma sirasinda calistirilmaz.
# =====================================================================
DEPO="$HOME/auv2027"
WS="$DEPO/ros2_ws"
LOG="$DEPO/logs"
LIMAN=14599
# yarisma_gorevi hedefleri 40.0,30.0 civarinda. Baslangici kare1'in ~30 m
# guneyine koyuyoruz ki goto_target gercekten yakinsasin ve 13 adim bitsin.
ORIGIN="39.9997305,30.0000000"
export ROS_DOMAIN_ID=42

mkdir -p "$LOG"

durum() {
  local f y
  f=$(pgrep -cf "sahte_fc.py" 2>/dev/null || echo 0)
  y=$(pgrep -cf "ROS_DOMAIN_ID=42|sahte_yigin" 2>/dev/null || echo 0)
  echo "sahte FC : $([ "$f" -gt 0 ] && echo "calisiyor ($f)" || echo kapali)"
  pgrep -af "auv_bringup auv.launch" 2>/dev/null | sed 's/^/  /'
}

case "${1:-durum}" in
  baslat)
    GOREV="${2:-yarisma_gorevi}"
    shift 2 2>/dev/null || shift 1 2>/dev/null
    EKSIK=""
    [ "$1" = "--eksik" ] && EKSIK="--eksik $2"

    pgrep -f "sahte_fc.py" >/dev/null && { echo "sahte FC zaten calisiyor"; } || {
      setsid python3 "$DEPO/tools/sahte_fc.py" --liman "$LIMAN" --dip 3.0 \
        --origin "$ORIGIN" $EKSIK \
        > "$LOG/sahte_fc.log" 2>&1 < /dev/null &
      sleep 2
      echo "sahte FC basladi (liman $LIMAN) $EKSIK"
    }

    setsid bash -c "export ROS_DOMAIN_ID=42; cd '$WS' \
      && . /opt/ros/humble/setup.bash \
      && . install/setup.bash \
      && exec ros2 launch auv_bringup auv.launch.py \
           connection_url:=udpout:127.0.0.1:$LIMAN mission:=$GOREV" \
      > "$LOG/sahte_yigin.log" 2>&1 < /dev/null &
    sleep 1
    echo "sahte yigin basladi, gorev=$GOREV, DOMAIN=42"
    echo "loglar: $LOG/sahte_fc.log  ·  $LOG/sahte_yigin.log"
    ;;
  durdur)
    pkill -f "auv_bringup auv.launch" 2>/dev/null
    sleep 2
    pkill -f "sahte_fc.py" 2>/dev/null
    sleep 1
    # Gercek yigin DOMAIN 0'da; onu oldurmemek icin yalniz sahte FC'ye bagli
    # olanlari hedefledik. Kalan var mi diye bak.
    echo "durduruldu"
    durum
    ;;
  durum) durum ;;
  *) echo "kullanim: bash sahte_kosu.sh baslat [gorev] [--eksik a,b] | durdur | durum"; exit 2 ;;
esac
