"""
face_tester.py — OPTIONAL pre-demo test of THIS project's own face engine.

(Renamed from listener.py so it can never overwrite the organisers' listener script.)

You do NOT need this file to play HUSH SIGNAL: face control is built
into the game itself (main.py starts face_controls.py automatically).

Run this on its own to check your webcam, lighting and gestures
before the demo:

    python face_tester.py

It opens the camera, shows the mirrored preview, and prints every
gesture it detects using the SAME engine as the game:
    head up/down/left/right (held)   mouth open -> Z   blink -> Space
Press q (in the preview window) or Ctrl+C to stop.
"""
import sys
import time

from face_controls import FaceGestureController


def main():
    face = FaceGestureController()
    if "--no-camera" in sys.argv:
        print("Camera skipped (--no-camera). Keyboard is all you need for the game.")
        return 0
    face.start()
    # give the camera thread a moment to open the device / fail cleanly
    for _ in range(30):
        if face.enabled or "keyboard control" in face.status:
            break
        time.sleep(0.1)
    if not face.enabled:
        print("Camera unavailable ->", face.status)
        print("The game itself will still run fine on keyboard.")
        face.stop()
        return 0
    print("Face tester live:", face.status)
    print("Look at the screen for ~1.5s to calibrate. Then try:")
    print("  turn/nod your head  -  open your mouth (Z)  -  blink (Space)")
    print("Press q in the preview window or Ctrl+C here to stop.")
    last_held = None
    try:
        import cv2
        while True:
            for action in face.pop_actions():
                print("PRESS:", action, " <- open mouth" if action == "z" else " <- blink")
            held = face.held_actions()
            if held != last_held:
                last_held = held
                print("HELD :", ",".join(sorted(held)) if held else "(neutral)")
            if face._preview is not None:
                cv2.imshow("HUSH SIGNAL face tester - q to quit",
                           cv2.cvtColor(face._preview, cv2.COLOR_RGB2BGR))
                if cv2.waitKey(30) & 0xFF == ord("q"):
                    break
            else:
                time.sleep(0.03)
    except KeyboardInterrupt:
        pass
    finally:
        face.stop()
        try:
            import cv2
            cv2.destroyAllWindows()
        except Exception:
            pass
    print("Face tester stopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
