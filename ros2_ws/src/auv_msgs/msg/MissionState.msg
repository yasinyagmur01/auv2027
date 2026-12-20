# Gorev FSM'inin durumu.
builtin_interfaces/Time stamp

uint8 PHASE_IDLE=0
uint8 PHASE_RUNNING=1
uint8 PHASE_PAUSED=2
uint8 PHASE_FINISHED=3
uint8 PHASE_ABORTED=4

uint8 phase
string mission_name
int32 step_index
int32 step_count
string step_name
float64 step_age_s
float64 step_timeout_s
float64 mission_age_s
string abort_reason      # neden durdu. ABORTED iken BOS BIRAKILMAZ.
string[] blocked_by      # eksik oldugu icin adimi engelleyen yetenekler
