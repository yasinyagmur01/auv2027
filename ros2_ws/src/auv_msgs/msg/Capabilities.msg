# O anda hangi yeteneklerin gercekten kullanilabilir oldugu. Gorev adimlari
# requires listesini buna karsi kontrol eder (MIMARI.md K2, bolum 4).
# Bu mesaj tek dogruluk kaynagidir: bir dugum "sensor var mi" diye kendi basina
# karar vermez, buraya bakar.
builtin_interfaces/Time stamp
bool attitude            # FC AHRS
bool heading             # pusula
bool depth               # harici barometre
bool altitude            # altimetre / eko sonar / DVL
bool position            # GNSS + EKF pos_horiz_valid
bool camera              # kamera akisi
bool battery             # batarya monitoru
string[] missing         # eksik olanlarin adlari, panelde gostermek icin
