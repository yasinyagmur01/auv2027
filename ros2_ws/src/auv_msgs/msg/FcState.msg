# Otopilotun kendi durumu. Baglanti yasi watchdog icin.
builtin_interfaces/Time stamp
uint8 sysid
uint8 compid
bool armed
string mode              # ArduSub kip adi: MANUAL, STABILIZE, DEPTH_HOLD, ...
uint32 custom_mode
bool connected           # son heartbeat link_timeout icinde mi
float64 link_age_s       # son heartbeat uzerinden gecen sure
uint32 sensors_present   # SYS_STATUS onboard_control_sensors_present
uint32 sensors_enabled
uint32 sensors_health
