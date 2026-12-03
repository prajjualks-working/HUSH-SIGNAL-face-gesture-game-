# HUSH SIGNAL — Demo-day checklist (face-gesture round)

## How the organisers' setup works
Their listener script watches your webcam and **presses real keyboard keys** for you:

| Your face            | Key it presses | In HUSH SIGNAL                              |
|----------------------|----------------|---------------------------------------------|
| Head up / down       | Up / Down      | fly up / down (hold the pose = keep flying) |
| Turn left / right    | Left / Right   | fly left / right                            |
| Open mouth           | Z              | start / restart, Hush Tractor               |
| Blink                | Space          | Pulse Shield (menus ignore it)              |

The game needs nothing special for this: it already reads **held keys every frame**
(`controls.py`), so a held gesture = continuous flight. Your only jobs are
**focus** and **not fighting over the webcam**.

## Playing with YOUR laptop camera (practice at home)
1. One-time install:  `pip install pygame opencv-python "mediapipe==0.10.14"`
2. Run:  `python main.py`  — the game opens your camera itself.
3. Look at the screen for ~2 seconds (it calibrates your neutral pose).
4. Turn / nod your head to fly, open your mouth for Z, blink for Space.
5. Camera not starting? The reason is printed in the terminal and shown at the
   bottom-left of the game window, with a fix hint. Keyboard always still works.

## Demo day with the organisers' listener
Their listener presses real keys for you, so the game must NOT also open the camera.
1. Keep their script in its own folder. Start **their listener first**.
2. Start the game with:  `python main.py --no-camera`
3. Click the game window once so it has keyboard focus. If focus is lost the round
   pauses and shows "PAUSED - click this window".
4. Test on the title screen: open your mouth -> the game must start.

## What "head-friendly" means in this build
- **Held keys work**: held arrow = smooth flight; release = glide to a stop.
- **Flicker bridging**: a released arrow still counts for 0.12 s (`INPUT_RELEASE_GRACE`
  in `config.py`), so a head wobbling around the detection line doesn't stutter.
- **Accidental blink / mouth = free**: Space only fires the shield when danger is
  close; Z only fires the Hush Tractor when it can help. Otherwise they are ignored
  and **cost no cooldown**.
- **Menus use Z only** (open mouth). A natural blink can't start or skip a screen.
  Game over ignores Z for 1 s (`MENU_LOCK`), and needs a fresh press after.
- **Generous timing**: Oru always warns ≥ 1.8 s; calm 12 s opening; wide hitboxes.
- **Focus pause**: unfocused window = paused, so a stolen focus never kills you.

## Knobs (all in config.py)
`INPUT_RELEASE_GRACE` (smoother head flight), `FREE_SPEED` (flight speed),
`MENU_LOCK`, `DANGER_RANGE` (how early the blink shield may fire),
`HUSH_COOLDOWN`, `SHIELD_COOLDOWN`, `ORU_WARN_START`, `OPENING_CALM_SECONDS`.

## Run the checks
`python check_combined.py`  → expect 73/73 (the face-model check is skipped
if `assets/models/` isn't there; that only matters for `--camera`).
