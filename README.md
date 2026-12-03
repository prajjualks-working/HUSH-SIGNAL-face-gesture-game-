# 🛸 HUSH SIGNAL: Astro-Hollow Rescue

A face-controlled UFO survival game built solo in Python and Pygame-CE. Swap your keyboard for a webcam and pilot your ship using head movements, mouth gestures, and blinks!

## 🎮 How to Play
*   **Fly:** Move your head Left / Right / Up / Down (Hold the gesture to keep flying).
*   **HUSH Tractor:** Open your mouth (or press Z) to dim your glow, pull energy cores, and clear small hazards.
*   **Pulse Shield:** Blink (or press Space) to activate your shield. It only fires when danger is near.
*   *(Keyboard works too! Arrow keys to fly, Z for Hush, Space for Shield)*

## 🛠️ Prerequisites
Make sure you have Python installed. You will also need to install the required libraries. Open your terminal (PowerShell or Command Prompt) and run:

`pip install pygame-ce opencv-python mediapipe numpy sounddevice`

## 🚀 How to Run the Game
1. Clone this repository or download the files.
2. Open PowerShell or your command prompt in the folder containing the game files.
3. Run the main file by typing:
   `python main.py`
4. Ensure your webcam is connected and the `CAMERA: KEYBOARD CONTROL` is toggled (if the webcam fails to load, you can play with just the keyboard).

## 🧠 Tech Stack
*   **Python** & **Pygame-CE** (Game Engine & Rendering)
*   **OpenCV** & **MediaPipe** (Real-time Face Mesh Tracking & Gesture Recognition)
*   **NumPy** (Data processing)
*   **SoundDevice** (Audio integration)

## 🏆 Acknowledgements
Built solo during the **Build Hours: Games Zone** AI Game Development Workshop hosted by the Microsoft Innovation Club at **VIT Chennai**.
