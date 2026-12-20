#!/usr/bin/env bash
# =====================================================================
# yigin.sh — ROS 2 yiginini baslatir / durdurur / durumunu soyler.
#
# SSH oturumu kapandiginda yigin olmemeli: setsid ile oturumdan koparilir.
# Jetson'da tmux ve screen yok, setsid var.
#
#   bash yigin.sh baslat | durdur | durum
#
# baslat: autostart=False ile kalkar, yani GOREV BASLATMAZ. Yalniz dugumler
#         ayaga kalkar, notr komut ve heartbeat yayinlanir. ARM ETMEZ.
# =====================================================================
DEPO="$HOME/auv2027"
WS="$DEPO/ros2_ws"
LOG_DIZIN="$DEPO/logs"
LOG="$LOG_DIZIN/yigin.log"
DESEN="bridge_node|vertical_node|dr_node|mission_node"

durum_yaz() {
  local n
  n=$(pgrep -cf "$DESEN" 2>/dev/null || echo 0)
  if [ "$n" -gt 0 ]; then
    echo "yigin CALISIYOR ($n dugum)"
    pgrep -af "$DESEN" | sed 's/^/  /'
    return 0
  fi
  echo "yigin KAPALI"
  return 1
}

case "${1:-durum}" in
  baslat)
    if pgrep -f "$DESEN" >/dev/null; then
      echo "yigin zaten calisiyor — dokunulmuyor"
      durum_yaz
      exit 0
    fi
    [ -d "$WS/install" ] || { echo "HATA: $WS/install yok, once colcon build"; exit 1; }
    mkdir -p "$LOG_DIZIN"
    echo "=== $(date '+%Y-%m-%d %H:%M:%S') yigin baslatiliyor ===" >> "$LOG"
    # setsid: SSH kapaninca SIGHUP gelmesin. Log dosyaya, terminale degil.
    setsid bash -c "cd '$WS' \
      && . /opt/ros/humble/setup.bash \
      && . install/setup.bash \
      && exec ros2 launch auv_bringup auv.launch.py" >> "$LOG" 2>&1 < /dev/null &
    sleep 1
    echo "baslatildi, log: $LOG"
    ;;
  durdur)
    if ! pgrep -f "$DESEN" >/dev/null; then
      echo "yigin zaten kapali"
      exit 0
    fi
    # Once ros2 launch'in kendisi: cocuklarini duzgun kapatsin.
    pkill -f "ros2 launch auv_bringup" 2>/dev/null
    sleep 3
    if pgrep -f "$DESEN" >/dev/null; then
      echo "dugumler hala ayakta, tek tek kapatiliyor"
      pkill -f "$DESEN" 2>/dev/null
      sleep 2
    fi
    pgrep -f "$DESEN" >/dev/null && { echo "KAPANMADI, kalanlar:"; pgrep -af "$DESEN"; exit 1; }
    echo "yigin durduruldu"
    echo "NOT: yigini durdurmak araci DISARM ETMEZ. Arac ARM ise: python tools/dur.py"
    ;;
  durum)
    durum_yaz
    ;;
  *)
    echo "kullanim: bash yigin.sh baslat|durdur|durum"; exit 2 ;;
esac
