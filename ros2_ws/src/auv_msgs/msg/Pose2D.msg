# Yerel duzlemde konum. origin yakalandigi noktaya gore ENU (x dogu, y kuzey).
# origin_valid false iken x/y anlamsizdir.
builtin_interfaces/Time stamp
float64 x_m
float64 y_m
float64 yaw_rad
bool valid
bool origin_valid
float64 origin_lat
float64 origin_lon
string estimator         # "dead_reckoning", "ekf", "gnss"
string reason
