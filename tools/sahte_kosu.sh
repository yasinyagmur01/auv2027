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

PID_FC="$LOG/.sahte_fc.sid"
PID_YIGIN="$LOG/.sahte_yigin.sid"

mkdir -p "$LOG"

durum() {
  local sid
  for ad in FC YIGIN; do
    eval "sid=\$(cat \"\$PID_$ad\" 2>/dev/null)"
    if [ -n "$sid" ] && kill -0 "-$sid" 2>/dev/null; then
      echo "sahte $ad : calisiyor (grup $sid)"
    else
      echo "sahte $ad : kapali"
    fi
  done
  # DOMAIN 42'de kac gorev dugumu var — bir taneden fazlaysa oksuz kalmis var
  local n
  n=$(pgrep -cf "[m]ission_node" 2>/dev/null || echo 0)   # [m] hilesi: pgrep kendi komut satirini saymasin
  echo "toplam mission_node sureci (butun domainler): $n"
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
      echo $! > "$PID_FC"
      sleep 2
      echo "sahte FC basladi (liman $LIMAN, grup $(cat "$PID_FC")) $EKSIK"
    }

    setsid bash -c "export ROS_DOMAIN_ID=42; cd '$WS' \
      && . /opt/ros/humble/setup.bash \
      && . install/setup.bash \
      && exec ros2 launch auv_bringup auv.launch.py \
           connection_url:=udpout:127.0.0.1:$LIMAN mission:=$GOREV" \
      > "$LOG/sahte_yigin.log" 2>&1 < /dev/null &
    echo $! > "$PID_YIGIN"
    sleep 1
    echo "sahte yigin basladi, gorev=$GOREV, DOMAIN=42, grup $(cat "$PID_YIGIN")"
    echo "loglar: $LOG/sahte_fc.log  ·  $LOG/sahte_yigin.log"
    ;;
  durdur)
    # pkill -f "auv_bringup auv.launch" KULLANILMAZ. Iki sebeple:
    #   1. Yalniz launcher'i oldurur; dugumler ayri sureclerdir ve oksuz kalip
    #      yasamaya devam eder. Bir kez yasandi: DOMAIN 42'de iki gorev dugumu
    #      ayni anda yayin yapti.
    #   2. Gercek yigin da ayni kalibi tasir; DOMAIN 0'daki calisan yigini
    #      vurur.
    # setsid her kosuyu kendi surec grubuna koydu. Grubun tamamini olduruyoruz:
    # launcher, dugumler ve sahte FC bir arada gider, baskasina dokunulmaz.
    for f in "$PID_YIGIN" "$PID_FC"; do
      [ -f "$f" ] || continue
      sid=$(cat "$f" 2>/dev/null)
      if [ -n "$sid" ] && kill -0 "-$sid" 2>/dev/null; then
        kill -TERM "-$sid" 2>/dev/null
        for _ in $(seq 1 10); do
          kill -0 "-$sid" 2>/dev/null || break
          sleep 1
        done
        kill -0 "-$sid" 2>/dev/null && kill -KILL "-$sid" 2>/dev/null
        echo "grup $sid durduruldu"
      fi
      rm -f "$f"
    done
    echo "durduruldu"
    durum
    ;;
  durum) durum ;;
  *) echo "kullanim: bash sahte_kosu.sh baslat [gorev] [--eksik a,b] | durdur | durum"; exit 2 ;;
esac
