# EKF3 durumu. pos_horiz_valid false ise konum tabanli hicbir adim calismaz.
builtin_interfaces/Time stamp
uint16 flags             # EKF_STATUS_REPORT.flags ham deger
bool attitude_valid
bool vel_horiz_valid
bool vel_vert_valid
bool pos_horiz_valid     # POS_HORIZ_REL veya POS_HORIZ_ABS
bool pos_vert_valid
bool const_pos_mode      # true ise yatay konum kestirimi YOK
float32 velocity_variance
float32 pos_horiz_variance
float32 pos_vert_variance
