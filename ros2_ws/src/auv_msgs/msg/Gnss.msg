# GNSS. 2027 sartnamesi 7.2.2 GPS/GNSS'i zorunlu tutuyor.
builtin_interfaces/Time stamp
uint8 fix_type           # 0 = fix yok, 2 = 2D, 3 = 3D, 4+ = DGPS/RTK
uint8 satellites
float64 lat              # derece
float64 lon              # derece
float64 alt_m
float64 hdop
bool valid               # fix_type >= 3 ve hdop makul
string reason
