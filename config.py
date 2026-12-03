"""
config.py — EVERY balance knob for HUSH SIGNAL lives here.
This is the first file to edit when you want to change how the game feels.
No other file needs to be opened for tuning.
"""

# ------------------------------------------------------------- camera control
# Built-in webcam face/head gestures (face_controls.py). The keyboard
# always works; the camera is an additional, optional input.
CAMERA_ENABLED = True        # set False, or HUSH_NO_CAMERA=1, to skip it
CAMERA_INDEX = 0
CAMERA_PREVIEW = True        # small mirrored preview in the corner
HEAD_YAW_THRESHOLD = 0.16    # head-turn sensitivity (nose offset / eye span)
HEAD_PITCH_THRESHOLD = 0.13  # nod sensitivity
MOUTH_OPEN_RATIO = 0.30      # lip gap / mouth width -> Z press
BLINK_EAR_THRESHOLD = 0.185  # eye aspect ratio below this -> Space press

# ------------------------------------------------------------- window / time
WIDTH, HEIGHT = 1280, 720
FPS = 60
ROUND_TIME = 120.0          # seconds until dawn / end of the signal window

# ------------------------------------------------------------- lanes & flight
LANES_Y = (238, 388, 538)            # the 3 cosmic-garden lanes (threat bands)
COLUMNS_X = (215, 340, 465, 590)     # reference columns (nearest-column logic)
START_LANE, START_COL = 1, 1
BASE_SCROLL = 190            # world speed at launch (px/s) — calm opening
MAX_SCROLL = 350             # world speed at the end of the round
OPENING_CALM_SECONDS = 12.0  # extra-generous spawns/warnings in the opening

# Free-range flight (head-gesture friendly): hold a direction to fly,
# pulse/tap it to nudge. The UFO is clamped to this safe rectangle.
FREE_SPEED = 365.0           # px/s while a direction is held
TAP_IMPULSE = 320.0          # velocity kick from a single tap / pulse
UFO_BOUNDS = (86, 880, 118, 648)   # min_x, max_x, min_y, max_y (centre)

# ------------------------------------------------------------- carrying & glow
MAX_CARRIED = 8              # dew crystals you can carry before you must bank
SIGNAL_TARGET = 18           # banked dew needed for a 100% signal
START_LIVES = 3

# ------------------------------------------------------------- Z: Hush Tractor
# One press: dims your glow (Oru's gaze passes over you) AND runs the
# tractor beam (pulls collectibles, clears SMALL hazards). Gesture-friendly.
HUSH_TIME = 2.0              # seconds it stays active per press
HUSH_COOLDOWN = 4.5
TRACTOR_RANGE = 320          # pull / clear radius

# ------------------------------------------------------------- Space: shield
SHIELD_TIME = 2.6            # seconds the pulse shield lasts
SHIELD_COOLDOWN = 7.0

# ------------------------------------------------------------- Old Oru attacks
ORU_INTERVAL_START = 10.5    # seconds between gaze attacks early on
ORU_INTERVAL_END = 7.0       # ... and late in the round
ORU_WARN_START = 2.5         # gaze warning time early (never below 1.8)
ORU_WARN_MIN = 1.8
ORU_BEAM_HEIGHT = 86

# ------------------------------------------------------------- power-ups
# Rare glowing orbs, distinct from dew crystals and energy cores.
# Fly into one to trigger it instantly. Kinds: shield / overload /
# chrono / multi (see game.apply_powerup).
POWERUP_INTERVAL = (9.0, 15.0)   # seconds between power-up spawns
OVERLOAD_TIME = 5.0              # Tractor Overload: vacuum all on-screen dew
CHRONO_TIME = 4.0                # Chrono-Slow Field duration
CHRONO_FACTOR = 0.55             # world scroll/hazard speed while slowed
MULTIPLIER_TIME = 8.0            # Score Multiplier Core duration
MULTIPLIER_FACTOR = 2            # points multiplier while active

# ------------------------------------------------------------- spawn pacing
CRYSTAL_CHAIN = 3            # crystals fly in chains of this many
HAZARD_INTERVAL_START = 2.6
HAZARD_INTERVAL_END = 1.30
BANK_FIRST_TIME = 9.0        # first Lily Pad station arrives this early
BANK_INTERVAL = (16.0, 22.0)
CORE_INTERVAL = (6.0, 9.5)
MOTH_INTERVAL = (20.0, 30.0)

# ------------------------------------------------------------- scoring
CRYSTAL_TOUCH_POINTS = 5     # for picking a dew crystal up
BANK_POINTS_PER_DEW = 25     # banked value, times the carry multiplier below
BANK_MULTIPLIER_STEP = 0.25  # carrying more = bigger multiplier = brighter glow
CORE_POINTS = 120
CLEAR_POINTS = 30
NEAR_MISS_POINTS = 15

# ------------------------------------------------------------- colours
NEON = (64, 255, 170)
CYAN = (92, 235, 255)
GOLD = (255, 213, 92)
RED = (255, 88, 78)
PALE = (226, 255, 240)
DEW = (150, 235, 255)

# ------------------------------------------------------------- head-gesture friendliness
# The organisers' listener turns face gestures into REAL key presses, so the
# game just has to be forgiving about how those presses arrive.
INPUT_RELEASE_GRACE = 0.12   # seconds a released arrow still counts (bridges flickery detection)
MENU_LOCK = 1.0              # Z is ignored this long after the game-over screen appears
DANGER_RANGE = 520           # blink (Space) shield only commits if a hazard is this close ahead
