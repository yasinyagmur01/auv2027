# ida-2.sezon — TUZAKLAR

> Belirti → neden → çözüm.

## BATT_MONITOR'u donanim olmadan acmak ARM'i tamamen kilitler

2026-12-21. `BATT_MONITOR=8` (DroneCAN) yazildi ama ortada DroneCAN batarya yok.
Sonuc: `PreArm: Battery 1 unhealthy` ve arac **hic ARM olamiyor**. Yazmadan once
on kontrol temizdi.

`SYS_STATUS.onboard_control_sensors_health` maskesinden gorunur:

| Ne zaman | health | PREARM_CHECK biti (0x10000000) |
|---|---|---|
| yazmadan once | `0x13319c07` | var |
| `BATT_MONITOR=8` iken | `0x03319c07` | **yok** |
| 0'a geri alindiktan sonra | `0x13319c07` | var |

Ders: takili olmayan bir sensoru parametreden "acmak" zararsiz degil. ArduPilot
yapilandirilmis ama cevap vermeyen sensoru ariza sayar ve ARM'i keser. Sensor
parametresi yalnizca donanim gercekten bagliyken acilir.

`BATT_MONITOR` su an 0. Guc modulunun nasil bagli oldugu ogrenilince dogru deger
muhtemelen 4 (analog gerilim + akim), 8 degil.

## Bes kanali pulseIn ile sirayla okumak hizi dortte bire dusurur

2026-12-21. `arduino_rc_okuyucu.ino` ~40 Hz bekleniyordu, olculen 11 Hz.
`pulseIn` ilgili pinde bir sonraki yukselen kenari bekler; alicinin kanallari
20 ms'lik cerceve icinde sirayla atesleniyor, bu yuzden CH1 okunduktan sonra
CH2'nin darbesi gecmis olur ve bir sonraki cerceve beklenir. Bes kanal x 20 ms
= 100 ms. Elle surus icin yeterli. Gerekirse cozum pin degisim kesmeleri.

## MANUAL_CONTROL DISARM halde FC'de hicbir iz birakmaz

2026-12-21. DISARM iken gonderilen `MANUAL_CONTROL` ne `RC_CHANNELS`'i ne
`SERVO_OUTPUT_RAW`'i kipirdatiyor; sekizi de 1500'de kaliyor. ArduSub
`MANUAL_CONTROL`'u RC kanallarina yazmiyor. Yani komutun sekiz iticiye nasil
dagildigi **yalniz ARM halde** gorulebilir.

Pilot girdisi failsafe'i uzerinden dolayli kanit uretmeyi de denedim, olmadi:
`MYGCS: heartbeat lost` mesaji `MANUAL_CONTROL`'un kesilmesiyle degil, bizim
sysid'imizin (254) `SYSID_MYGCS` ile eslesmemesiyle ilgili. Komutu geri verince
duzelmedi, yani bu mesaj kanit olarak kullanilamaz.

## MOT_SPIN_ARM = 0.1 — ARM eder etmez sekiz itici doner

2026-12-21 okundu. Cubuga dokunmadan, ARM komutunun kendisi sekiz iticiyi de
%10 gazda dondurur. Pervaneler takili ve guc acikken ARM etmek, hicbir komut
vermeden pervanelerin donmesi demektir.
