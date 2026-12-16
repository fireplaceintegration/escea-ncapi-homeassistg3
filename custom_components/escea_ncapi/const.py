"""Constants for the Escea NCAPI integration."""

from datetime import timedelta

DOMAIN = "escea_ncapi"

# Spec: NCAPI always listens on port 80.
DEFAULT_PORT = 80

# The spec warns the fire returns 408 if polled too often. The vendor demo
# suggests ~10 s; 15 s is a comfortable, gentle default.
SCAN_INTERVAL = timedelta(seconds=15)

# Spec: target temperature is 100..380 deci-Celsius (10.0..38.0 C).
MIN_TEMP_DECI_C = 100
MAX_TEMP_DECI_C = 380

# Spec: the fire reports -1000 when it has not yet heard from the remote.
ROOM_TEMP_UNKNOWN = -1000

FIRE_TYPE_GAS = "gas"
FIRE_TYPE_ELECTRIC = "electric"

# All values of the "state" field defined in the spec.
FIRE_STATES = [
    "off",
    "starting",
    "retrying",
    "igniting",
    "heating",
    "burn_off",
    "cool_down",
    "gas_adjust",
    "pilot_only",
    "shutting_down",
    "error",
]
