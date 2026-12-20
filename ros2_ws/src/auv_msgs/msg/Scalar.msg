# Tek sayilik olcum. valid=false ise value'ya BAKILMAZ.
# Sensor yoksa, veri bayatsa ya da kestirim guvenilmezse valid=false (MIMARI.md K1).
builtin_interfaces/Time stamp
float64 value
bool valid
string reason        # valid=false iken nedeni: "sensor_yok", "bayat", "menzil_disi"
