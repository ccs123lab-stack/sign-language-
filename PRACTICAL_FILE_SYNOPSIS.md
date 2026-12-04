# CBSE Class 12 Computer Science / Artificial Intelligence (Subject Code 843)

## Practical File Synopsis

**Project Title:** Sign Language Alphabet Recognition + Camera Rock-Paper-Scissors vs. Computer

**File Name:** `app.py` (single-file Streamlit application)

**Student Details placeholders in sidebar:**
- Name: fill in your name
- Class: XII
- Roll No: fill in your roll number
- Subject: AI / CS Practical
- Subject Code: 843

---

## Aim

To create a lightweight, fast, single-file Python web application using **Streamlit** that combines:

1. **Sign Language Detection** for basic signs and A-Z style alphabet recognition using **OpenCV** and **MediaPipe 21-point hand landmarks**, with simple geometric finger-counting rules and a Sentence Builder.
2. **Camera-based Rock-Paper-Scissors vs. Computer**, where **Rock = closed fist**, **Paper = open palm**, and **Scissors = peace sign**, with a split-screen layout and scoreboard.

No external `.h5`, `.pkl`, dataset, or trained-model download is required.

---

## Software Used

- **Python 3** (recommended Python 3.10 / 3.11 / 3.12)
- **Streamlit** — web application framework
- **OpenCV (`opencv-python`, imported as `cv2`)** — camera image decoding, colour conversion, landmark drawing
- **MediaPipe (`mediapipe`, `mediapipe.solutions.hands`)** — fast 21-point hand landmark detection
- **NumPy** — image arrays and distance calculations
- **Pillow (`PIL`)** — image opening / RGB conversion
- **Web browser** — app interface and webcam access
- **pip** — package installation

**Install command:**
```bash
pip install streamlit opencv-python mediapipe numpy pillow
```

**Run command:**
```bash
streamlit run app.py
```

---

## Hardware Used

- Standard school/home laptop or desktop computer
- Built-in webcam or external USB webcam
- Camera permission granted in the browser
- Optional: internet connection for package installation
- Reasonable lighting and a plain background for good hand detection

---

## Working Principle

1. The student opens the app in a browser using `streamlit run app.py`.
2. Streamlit shows a clean page with a sidebar and two tabs.
3. The camera box captures an image using `LIVE OpenCV VideoCapture + st.empty`.
4. OpenCV decodes the image and converts it to **RGB**.
5. **MediaPipe Hands** detects one hand and returns **21 landmarks** (fingertips, knuckles, wrist, palm points).
6. The app applies simple geometry:
   - distance from fingertip to wrist,
   - distance from fingertip to knuckle,
   - thumb movement,
   - number of extended fingers,
   - approximate C/O shape.
7. **Tab 1: Sign Language Detector**
   - Basic mode recognises simple signs such as **Hello / Thank You, Yes, No, I Love You, A, B, C**.
   - A-Z mode uses best-effort static letter rules.
   - Detected hand landmarks are drawn.
   - A clean result box shows the detected sign.
   - The **Sentence Builder** appends detected signs; space/backspace/clear buttons are provided.
   - The app clearly notes that it is **not a full ASL translator**; real ASL uses movement, location, palm orientation, grammar and facial expression. **J and Z need motion** and are not fully tracked.
8. **Tab 2: Rock-Paper-Scissors vs. PC**
   - Left box: user camera feed and detected move.
   - Right box: computer random choice shown as large emoji **🪨 📄 ✂️**.
   - `random.choice()` picks PC move.
   - `rps_outcome()` applies rules: rock beats scissors, scissors beats paper, paper beats rock, equal move = draw.
   - **Play Round / Capture Move** updates **User Wins / PC Wins / Draws**.
9. The design is intentionally simple: standard Streamlit components, minimal CSS, no heavy animation, no dark cyberpunk theme, no external model files.

---

## Sample URL pattern (not a live claim)

A deployed Streamlit Community Cloud app usually has this form:

```text
https://<app-name>.streamlit.app
```

For example, a sample/placeholder URL for this project could look like:

```text
https://cbse-sign-language-rps.streamlit.app
```

> **Note:** this is only a sample naming pattern. A real public URL is created only after pushing `app.py`, `requirements.txt`, etc. to GitHub and deploying on **Streamlit Community Cloud** at `https://share.streamlit.io`, choosing main file `app.py`. The URL name is chosen during deployment and must not be invented in advance.

---

## Deploy on Streamlit Community Cloud (via GitHub repo)

1. Push these files to GitHub repo `main` branch:
   - `app.py`
   - `requirements.txt`
   - `PRACTICAL_FILE_SYNOPSIS.md`
   - `README.md`
2. Go to **https://share.streamlit.io**.
3. Click **New app**.
4. Select your GitHub repository, branch `main`, main file `app.py`.
5. Click **Deploy**.
6. Use the generated public link, e.g. `https://<app-name>.streamlit.app`.

**Streamlit Cloud Linux note:** MediaPipe/OpenCV may need system packages. If needed, add `packages.txt`:
```text
libgl1
libglib2.0-0
```

---

## 5 Viva Questions with Answers

### Q1. Why did you choose Streamlit for this CBSE practical?

**Answer:** Streamlit lets a Class 12 student build a clean web app in pure Python without HTML/JavaScript frontend work. Standard widgets like `st.title`, `st.sidebar`, `st.tabs`, `LIVE OpenCV VideoCapture + st.empty`, `st.columns`, `st.metric`, `st.button`, `st.text_area`, `st.image`, `st.success`, `st.info` make the app simple, lightweight and fast. It is easy to run with `streamlit run app.py`.

### Q2. What is MediaPipe Hands, and why are 21 landmarks useful?

**Answer:** MediaPipe Hands is a real-time hand-tracking model. It detects one or more hands and returns **21 landmarks** per hand: wrist, thumb joints, finger knuckles, fingertips and palm points. For each landmark it gives **x, y, z** coordinates. In this project, landmarks 4/8/12/16/20 are fingertips and landmarks 0, 2, 3, 5, 6, 9, 10, 14, 17, 18 etc. are used to calculate distances. This is faster and simpler than training a separate sign-language model.

### Q3. How does your app count fingers and classify signs?

**Answer:** The app converts landmarks into boolean finger states. For index/middle/ring/pinky, a finger is considered extended if its tip is farther from the wrist than its knuckle, with a small vertical check. Thumb is considered extended if it moves sideways away from the palm. Then simple rules classify signs. Examples:
- **Rock:** 0 extended fingers (closed fist).
- **Paper:** 4 extended fingers (open palm).
- **Scissors:** index + middle only.
- **I Love You:** thumb + index + pinky, middle + ring folded.
- **A:** closed fist with thumb to the side.
- **B:** four fingers up, thumb folded.
- **C:** curved hand leaving space between thumb and fingers.

### Q4. How does Rock-Paper-Scissors vs. Computer work?

**Answer:** The user's camera image is analysed to detect **rock / paper / scissors**. When **Play Round / Capture Move** is pressed, `random.choice(["rock", "paper", "scissors"])` chooses the PC move. `rps_outcome()` checks:
- same move → **draw**
- rock beats scissors
- scissors beats paper
- paper beats rock

The app updates `st.session_state.rps_score` with **user**, **pc**, and **draw** counts and displays **User Wins / PC Wins / Draws**.

### Q5. Is this app a full Sign Language Translator? What are its limitations?

**Answer:** No. It is a lightweight CBSE practical demo. It recognises basic signs and a best-effort static A-Z subset using geometric rules, not a trained full ASL model. Real sign language also uses **motion, hand location, palm orientation, two hands, facial expression and grammar**. **J and Z need motion**. Accuracy depends on lighting, background, camera quality, hand size, framing and whether the hand is held clearly. A research-grade translator would need a labelled dataset, machine-learning/deep-learning model, motion tracking, testing and careful accessibility review.
