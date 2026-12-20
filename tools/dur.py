#!/usr/bin/env python3
"""dur — acil durdurma. Araci DISARM eder, baska hicbir sey yapmaz.

Dogrudan FC'ye MAVLink ile gider: Jetson'daki ROS yigini kilitlenmis, cokmus
ya da hic calismiyor olsa bile ise yarar. Yarisma yazilimina bagli degildir.

    python dur.py

MOT_SPIN_ARM=0.1 oldugu icin arac ARM kaldigi surece sekiz itici de %10 gazda
doner, hicbir komut gelmese bile. Durdurmanin tek yolu DISARM'dir.
"""

import sys
import time

try:
    from pymavlink import mavutil
except ImportError:
    sys.exit("pymavlink gerekli:  pip install pymavlink")

FC_ADRES = "tcp:192.168.3.30:5760"
ZORLA_SIHIRLI_SAYI = 21196      # ArduPilot: hareket halindeyken de disarm et


def disarm_gonder(m, zorla: bool) -> None:
    m.mav.command_long_send(
        m.target_system, m.target_component,
        mavutil.mavlink.MAV_CMD_COMPONENT_ARM_DISARM, 0,
        0,                                      # param1: 0 = disarm
        ZORLA_SIHIRLI_SAYI if zorla else 0,
        0, 0, 0, 0, 0)


def main() -> int:
    print("FC'ye baglaniliyor: %s" % FC_ADRES)
    m = mavutil.mavlink_connection(FC_ADRES, source_system=254,
                                   source_component=190)
    if m.wait_heartbeat(timeout=10) is None:
        print("FC'den heartbeat gelmedi. BAGLANTI YOK, DISARM GONDERILEMEDI.")
        print("Fisi cek ya da ana guc anahtarini kapat.")
        return 2

    if not m.motors_armed():
        print("arac zaten DISARM.")
        return 0

    # Once normal disarm. ArduPilot hareket halindeyken bunu reddedebilir,
    # o yuzden tutmazsa zorla gonderilir.
    for deneme, zorla in ((1, False), (2, True), (3, True)):
        disarm_gonder(m, zorla)
        print("disarm gonderildi (deneme %d%s)" % (deneme, ", zorla" if zorla else ""))
        t0 = time.time()
        while time.time() - t0 < 1.5:
            m.recv_match(type='HEARTBEAT', blocking=True, timeout=0.5)
            if not m.motors_armed():
                print("DISARM EDILDI.")
                return 0

    print("DISARM TUTMADI. Fisi cek ya da ana guc anahtarini kapat.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
