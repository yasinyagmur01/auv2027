# Puan ve bonus getiren olaylar. Sartname Tablo 3 ve Tablo 4.
# Kare Giris Bildirimi (+5) ve Tespit Kaydi (+5) bonuslari KKY'de zaman damgasiyla
# gosterim ister; zaman damgasi bu mesajdan gelir. Jetson'da NTP yok, saat elle
# ayarlanir (HABERLESME.md bolum 7).
builtin_interfaces/Time stamp

string KIND_SQUARE_ENTER=square_enter
string KIND_SQUARE_EXIT=square_exit
string KIND_SURFACE=surface
string KIND_DIVE=dive
string KIND_DETECTION=detection
string KIND_ARRIVAL=arrival
string KIND_GPS_FIX_WINDOW=gps_fix_window

string kind
string label             # "Kare 1", "Kare 2", "Varis"
float64 lat
float64 lon
bool position_valid
float64 confidence       # tespit icin 0..1
string note
