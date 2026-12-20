# ROS 2 çalışma alanı

Araç üstü yazılım. Jetson'da (`tunga-orin`) koşar — şartname 7.2.2: bütün karar ve
kontrol yazılımı araç üzerindeki bilgisayarda çalışmalıdır.

ROS 2 Humble, Python. Tasarım ilkeleri ve topic sözleşmesi: `../docs/MIMARI.md`.

## Paketler

| Paket | Ne yapar |
|---|---|
| `auv_msgs` | 17 mesaj. Her durum mesajı `valid` ve `reason` taşır |
| `auv_mav_bridge` | FC ile tek geçiş noktası. Yetenek kapısı, komut çoklayıcısı, watchdog |
| `auv_state` | Dikey durum (derinlik/irtifa), dead reckoning, seyir izi |
| `auv_control` | Oto Kerteriz ve Oto İrtifa (şartname 7.2.2 zorunlu) |
| `auv_mission` | Görev FSM'i, 11 adım, ön koşul kapıları |
| `auv_bringup` | Tek komutla yığın + saha hazırlık kontrolü |

## Derleme

```bash
ssh jetson
cd ~/auv2027/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

`--symlink-install` sayesinde Python değişiklikleri yeniden derlemeden geçerli olur;
yalnız `auv_msgs` değişirse yeniden derlemek gerekir.

## Çalıştırma

```bash
ros2 launch auv_bringup auv.launch.py                            # bütün yığın
ros2 launch auv_bringup auv.launch.py mission:=kerteriz_gosterimi
ros2 run auv_bringup hazirlik                                    # saha kontrolü, SALT OKUMA
```

Görev **hiçbir zaman kendiliğinden başlamaz** (şartname 7.3.1: başlatma butonuna hakem
basar). Başlatmak ve durdurmak için:

```bash
ros2 service call /auv/mission/check std_srvs/srv/Trigger   # başlatılabilir mi, hiçbir şey yapmaz
ros2 service call /auv/mission/start std_srvs/srv/Trigger   # başlat
ros2 service call /auv/mission/abort std_srvs/srv/Trigger   # hemen durdur
```

`/auv/mission/start` eksik yetenek varsa **reddeder**.

Oto Kerteriz / Oto İrtifa gösterimi ayrı başlatılır — görev düğümüyle **aynı anda
çalıştırılmaz**:

```bash
ros2 launch auv_control hold.launch.py mode:=both target:=1.5
```

## Laptoptan Jetson'a kod gönderme

Jetson'ın GitHub'a HTTPS çıkışı yok (modem TCP 443'ü engelliyor). Laptoptan doğrudan
push edilir; Jetson'ın çalışma ağacı kendiliğinden güncellenir
(`receive.denyCurrentBranch=updateInstead`):

```bash
git push ssh://qayra@192.168.3.30/home/qayra/auv2027 main
```

## Testler

Donanım ve ROS gerekmez, kaynak ağacından koşar:

```bash
cd src/<paket> && python -m pytest test/ -q
```

| Paket | Test |
|---|---|
| `auv_mav_bridge` | 14 |
| `auv_state` | 8 |
| `auv_control` | 14 |
| `auv_mission` | 18 |

`auv_mission/conftest.py` kardeş paketleri kaynak ağacından bulur, bu yüzden testler
derlemeden önce de koşar.

## Kalibre edilmemiş değerler

Bunlar ölçülmeden otonom seyir denenmemeli:

| Ne | Nerede | Durum |
|---|---|---|
| Gaz → hız tablosu | `auv_state/config/speed_table.csv` | **ölçülmedi**, kaba tahmin |
| Yanal itiş oranı | `auv_state/auv_state/dr_node.py`, ileri tablonun %50'si | **varsayım** |
| Tam gazda dönüş hızı | `dr_node` parametresi `yaw_rate_full_dps=60.0` | **varsayım** |
| Kerteriz PID kazançları | `auv_control/auv_control/holds.py` | **ayarlanmadı** |
| İrtifa PID kazançları | aynı dosya | **ayarlanmadı** |
