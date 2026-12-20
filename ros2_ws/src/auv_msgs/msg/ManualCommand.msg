# FC'ye gidecek hareket komutu. Eksenler -1.0 .. +1.0 normalize.
# MAVLink MANUAL_CONTROL'e cevrilir (x,y,z,r -> -1000..1000, z 0..1000).
# Bu topige herkes yazabilir ama FC'ye yalnizca auv_mav_bridge yazar (MIMARI.md K3).
builtin_interfaces/Time stamp
string source            # "teleop", "mission", "heading_hold", ... - kim gonderdi
float64 forward          # +ileri
float64 lateral          # +saga
float64 vertical         # +yukari (yuzeye)
float64 yaw              # +saga donus
bool neutral             # true ise butun eksenler nötr, digerlerine bakilmaz
