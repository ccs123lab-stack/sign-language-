"""
CBSE Class 12 Computer Science / Artificial Intelligence (Subject Code 843)

Single-file, lightweight Streamlit practical.

App:
    Sign Language Alphabet Recognition (A-Z / basic gestures)
    + Live Camera Rock-Paper-Scissors vs. Computer

No external .h5 / .pkl model downloads. Uses MediaPipe 21-point hand landmarks
and simple geometric finger-counting rules so a Class 12 student can explain it.

LIVE CAMERA, NOT TAKE PHOTO
---------------------------
This app uses OpenCV VideoCapture + st.empty + st.fragment(run_every=...)
for a fast, non-blocking live webcam feed. It does NOT use st.camera_input.
On a school laptop, keep one hand inside the frame, well lit, hold still.

Run:
    pip install streamlit opencv-python mediapipe numpy pillow
    streamlit run app.py

Not a full ASL translator, not a commercial medical device.
"""

# ---------------------------------------------------------------------------
# Imports
# ---------------------------------------------------------------------------
import os
import random
from typing import Dict, List, Optional, Tuple

import numpy as np
import streamlit as st

try:
    import cv2
except Exception as exc:
    cv2 = None
    CV2_IMPORT_ERROR = str(exc)
else:
    CV2_IMPORT_ERROR = ""

try:
    import mediapipe as mp
except Exception as exc:
    mp = None
    MP_IMPORT_ERROR = str(exc)
else:
    MP_IMPORT_ERROR = ""

MP_DETECTOR_ERROR = ""

# Vendored MediaPipe Tasks model. No internet/model download is needed at run time.
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")

# Hand skeleton connections. Same 21-landmark order used by MediaPipe Hands.
HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),       # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),       # index
    (5, 9), (9, 10), (10, 11), (11, 12),  # middle
    (9, 13), (13, 14), (14, 15), (15, 16),# ring
    (13, 17), (17, 18), (18, 19), (19, 20),# pinky
    (0, 17),                              # palm
]


# ---------------------------------------------------------------------------
# Clean, minimal CBSE-style UI. No dark theme, no heavy animation.
# ---------------------------------------------------------------------------
SIMPLE_CSS = """
<style>
/* Low-polish, old-type classroom UI: plain text, square borders, no animation. */
html, body, [class*="css"], button, input, textarea {
    font-family: "Times New Roman", Times, serif !important;
}
.block-container { padding-top: 1rem; max-width: 1100px; }
h1, h2, h3, h4 { font-family: "Times New Roman", Times, serif !important; font-weight: 700; }
.cbse-box { border: 1px solid #000; border-radius: 0; padding: 1rem; background: #fff; box-shadow: none; }
.result-box { border: 1px solid #000; border-radius: 0; padding: .8rem; text-align: left;
              font-size: 1.1rem; font-weight: 400; background: #fff; margin: .5rem 0; box-shadow: none; }
.score-box { border: 1px solid #000; border-radius: 0; padding: .8rem; text-align: center; background: #fff; box-shadow: none; }
video, img { border-radius: 0; }
button, [role="button"] { border-radius: 0 !important; box-shadow: none !important; }
</style>
"""


# ---------------------------------------------------------------------------
# Sign data
# ---------------------------------------------------------------------------
BASIC_SIGNS: Dict[str, str] = {
    "Hello": "Open palm; wave lightly in real ASL.",
    "Thank You": "Open palm from chin forward in real ASL.",
    "Yes": "Closed fist; nod up/down.",
    "No": "Index + middle; tap down toward thumb in real ASL.",
    "I Love You": "Thumb + index + pinky; middle + ring folded.",
    "A": "Closed fist; thumb to side.",
    "B": "Four fingers up; thumb folded.",
    "C": "Curve hand like C; space between thumb and fingers.",
}

RPS_MOVES = ["rock", "paper", "scissors"]
RPS_EMOJI = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}
RPS_LABEL = {"rock": "Rock", "paper": "Paper", "scissors": "Scissors"}
RPS_BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


# ---------------------------------------------------------------------------
# Streamlit state + safe fragment decorator
# ---------------------------------------------------------------------------
def init_state() -> None:
    """Create session-state values once per browser session."""
    defaults = {
        "sentence_parts": [],
        "rps_score": {"user": 0, "pc": 0, "draw": 0},
        "last_rps": None,
        "live_sign_camera": True,
        "live_rps_camera": True,
        "sign_label": "Starting live camera...",
        "sign_hand_found": False,
        "sign_states": {},
        "rps_user_move": None,
        "rps_hand_found": False,
        "rps_states": {},
        "student_name": "Student Name",
        "roll_no": "Roll No",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def fragment(**kwargs):
    """Use st.fragment when available; otherwise run once. Streamlit latest supports run_every."""
    if hasattr(st, "fragment"):
        return st.fragment(**kwargs)
    return lambda fn: fn


# ---------------------------------------------------------------------------
# MediaPipe + camera helpers
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_hand_detector():
    """
    Load MediaPipe Tasks HandLandmarker once.

    Works with current MediaPipe (including Python 3.14 Streamlit Cloud).
    Uses a vendored `hand_landmarker.task`; no runtime model download.
    """
    global MP_DETECTOR_ERROR
    if mp is None:
        MP_DETECTOR_ERROR = MP_IMPORT_ERROR or "mediapipe is not installed"
        return None
    try:
        if not os.path.exists(MODEL_PATH):
            MP_DETECTOR_ERROR = f"Missing vendored model: {MODEL_PATH}"
            return None

        # MediaPipe Tasks API. Legacy `mp.solutions` is not required.
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,                         # one hand keeps it simple/fast
            min_hand_detection_confidence=0.5,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        detector = vision.HandLandmarker.create_from_options(options)
        MP_DETECTOR_ERROR = ""
        return detector
    except Exception as exc:
        MP_DETECTOR_ERROR = str(exc)
        try:
            print(f"MediaPipe HandLandmarker could not start: {exc}")
        except Exception:
            pass
        return None


@st.cache_resource(show_spinner=False)
def get_camera(index: int = 0):
    """Open the default webcam once. Reuse it for fast live frames."""
    if cv2 is None:
        return None
    cap = cv2.VideoCapture(index)
    try:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
    except Exception:
        pass
    return cap


def read_live_frame(cap) -> Optional[np.ndarray]:
    """Read one RGB frame from OpenCV. Returns None if no frame is ready."""
    if cv2 is None or cap is None:
        return None
    try:
        if not cap.isOpened():
            return None
        ok, frame_bgr = cap.read()
        if not ok or frame_bgr is None:
            return None
        frame_bgr = cv2.flip(frame_bgr, 1)  # mirror webcam like a normal video call
        return cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Geometry: MediaPipe 21 landmarks -> finger states
# ---------------------------------------------------------------------------
def dist(a, b) -> float:
    """Euclidean distance between two landmarks."""
    return float(np.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2))


def palm_size(lm) -> float:
    """Approximate hand size so rules work for near/far hands."""
    return max(dist(lm[0], lm[5]), dist(lm[0], lm[9]), 1e-6)


def finger_states(lm) -> Dict[str, bool]:
    """
    Simple finger counting using MediaPipe's 21 landmarks.

    index/middle/ring/pinky extended: tip farther from wrist than knuckle.
    thumb extended: thumb tip moves sideways away from palm.
    """
    size = palm_size(lm)
    wrist = lm[0]

    index = dist(lm[8], wrist) > dist(lm[6], wrist) * 1.10 and lm[8].y < lm[6].y + 0.04
    middle = dist(lm[12], wrist) > dist(lm[10], wrist) * 1.10 and lm[12].y < lm[10].y + 0.04
    ring = dist(lm[16], wrist) > dist(lm[14], wrist) * 1.10 and lm[16].y < lm[14].y + 0.04
    pinky = dist(lm[20], wrist) > dist(lm[18], wrist) * 1.10 and lm[20].y < lm[18].y + 0.04

    thumb = dist(lm[4], lm[2]) > dist(lm[3], lm[2]) * 1.12 and dist(lm[4], lm[5]) > size * 0.18

    return {
        "thumb": bool(thumb),
        "index": bool(index),
        "middle": bool(middle),
        "ring": bool(ring),
        "pinky": bool(pinky),
    }


def finger_count(states: Dict[str, bool], include_thumb: bool = False) -> int:
    keys = ["index", "middle", "ring", "pinky"] + (["thumb"] if include_thumb else [])
    return sum(1 for k in keys if states[k])


def is_c_shape(lm, states: Dict[str, bool]) -> bool:
    """Simple C-shape heuristic: curved hand, not closed fist, not fully open."""
    size = palm_size(lm)
    no_full_fingers = finger_count(states, include_thumb=False) == 0
    not_closed = dist(lm[4], lm[8]) > size * 0.25
    not_fully_open = dist(lm[4], lm[8]) < size * 1.35
    return no_full_fingers and not_closed and not_fully_open


# ---------------------------------------------------------------------------
# Sign classification
# ---------------------------------------------------------------------------
def classify_basic_sign(lm, states: Dict[str, bool]) -> str:
    """Rule-based basic CBSE demo signs."""
    thumb = states["thumb"]
    index = states["index"]
    middle = states["middle"]
    ring = states["ring"]
    pinky = states["pinky"]
    count4 = finger_count(states)

    if thumb and index and pinky and not middle and not ring:
        return "I Love You"
    if is_c_shape(lm, states):
        return "C"
    if count4 == 0 and not thumb:
        return "Yes"
    if count4 == 0 and thumb:
        return "A"
    if index and middle and not ring and not pinky:
        return "No"
    if count4 == 4 and not thumb:
        return "B"
    if count4 == 4:
        return "Hello / Thank You"
    if count4 <= 1 and thumb:
        return "C"
    return "Unknown"


def classify_letter(lm, states: Dict[str, bool]) -> str:
    """
    Best-effort rule-based A-Z classifier for a STATIC hand shape.

    For Viva: no ML model, no dataset, just geometry. J/Z need motion.
    Some letters share similar static shapes; Unknown is shown when unclear.
    """
    size = palm_size(lm)
    thumb = states["thumb"]
    index = states["index"]
    middle = states["middle"]
    ring = states["ring"]
    pinky = states["pinky"]
    count4 = finger_count(states)

    if is_c_shape(lm, states):
        return "C"
    if count4 == 0 and dist(lm[4], lm[8]) < size * 0.35 and dist(lm[4], lm[12]) < size * 0.55:
        return "O"
    if count4 == 4 and not thumb:
        return "B"
    if count4 == 4 and thumb:
        return "B"
    if thumb and index and pinky and not middle and not ring:
        return "I Love You (not one A-Z letter)"
    if thumb and pinky and not index and not middle and not ring:
        return "Y"
    if pinky and not index and not middle and not ring and not thumb:
        return "I"
    if index and middle and ring and not pinky:
        return "W"
    if index and middle and not ring and not pinky:
        if thumb:
            return "K"
        return "U" if dist(lm[8], lm[12]) < size * 0.12 else "V"
    if index and not middle and not ring and not pinky:
        if thumb:
            return "G"
        if dist(lm[8], lm[7]) < dist(lm[7], lm[6]) * 1.05:
            return "X"
        return "D"
    if middle and ring and pinky and not index:
        return "F"
    if not index and not middle and not ring and not pinky:
        return "A" if thumb else "S"
    return "Unknown"


def classify_rps(lm, states: Dict[str, bool]) -> str:
    """
    Rock-Paper-Scissors:
        rock = closed fist (0 fingers)
        paper = open palm (4 fingers)
        scissors = index + middle only (peace sign)
    """
    index = states["index"]
    middle = states["middle"]
    ring = states["ring"]
    pinky = states["pinky"]
    count4 = finger_count(states)

    if index and middle and not ring and not pinky:
        return "scissors"
    if count4 >= 3:
        return "paper"
    if count4 == 0:
        return "rock"
    if count4 >= 2:
        return "paper"
    return "rock"


def draw_landmarks(annotated_rgb: np.ndarray, lm) -> None:
    """Draw simple 21-point hand skeleton on an RGB image using OpenCV."""
    h, w = annotated_rgb.shape[:2]
    points = [(int(p.x * w), int(p.y * h)) for p in lm]
    for a, b in HAND_CONNECTIONS:
        if a < len(points) and b < len(points):
            cv2.line(annotated_rgb, points[a], points[b], (0, 0, 255), 2)
    for x, y in points:
        cv2.circle(annotated_rgb, (x, y), 3, (0, 255, 0), -1)


def extract_landmarks(hands, rgb_image: np.ndarray):
    """
    Return a list of 21 landmarks for one hand, or None.

    Supports current MediaPipe Tasks and, if present, legacy MediaPipe Solutions.
    """
    rgb_image = np.ascontiguousarray(rgb_image.astype(np.uint8))

    # Current MediaPipe Tasks API.
    if hasattr(hands, "detect"):
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_image)
        results = hands.detect(mp_image)
        if getattr(results, "hand_landmarks", None):
            return results.hand_landmarks[0]
        return None

    # Backwards compatibility for older MediaPipe `solutions` builds.
    if hasattr(hands, "process"):
        results = hands.process(rgb_image)
        if getattr(results, "multi_hand_landmarks", None):
            return results.multi_hand_landmarks[0].landmark
        return None

    return None


def analyse_image(rgb_image: np.ndarray, hands, mode: str = "basic") -> Tuple[np.ndarray, str, Dict[str, bool], bool]:
    """Detect one hand, draw landmarks, classify label. Returns annotated RGB + label + states + hand_found."""
    annotated = rgb_image.copy()
    empty = {"thumb": False, "index": False, "middle": False, "ring": False, "pinky": False}

    if cv2 is None or hands is None or mp is None:
        return annotated, "MediaPipe/OpenCV not installed", empty, False

    try:
        lm = extract_landmarks(hands, rgb_image)
    except Exception as exc:
        return annotated, f"Detection error: {exc}", empty, False

    if lm is None or len(lm) < 21:
        return annotated, "No hand found", empty, False

    states = finger_states(lm)
    try:
        draw_landmarks(annotated, lm)
    except Exception:
        pass

    if mode == "alphabet":
        label = classify_letter(lm, states)
    elif mode == "rps":
        label = classify_rps(lm, states)
    else:
        label = classify_basic_sign(lm, states)

    return annotated, label, states, True


def show_landmark_status(states: Dict[str, bool], hand_found: bool) -> None:
    if not hand_found:
        st.warning("No hand found. Keep one hand inside the camera box, well lit, hold still.")
        return
    pretty = ", ".join(k.capitalize() for k, v in states.items() if v) or "no extended fingers"
    st.caption(f"Fingers detected: {pretty}")


# ---------------------------------------------------------------------------
# LIVE CAMERA fragments. Not st.camera_input / not take photo.
# ---------------------------------------------------------------------------
@fragment(run_every=0.15)
def live_sign_camera(hands, mode: str, placeholder_key: str) -> None:
    """Fast non-blocking live webcam fragment for Sign Language Detector."""
    if not st.session_state.get("live_sign_camera", True):
        st.info("Live camera paused.")
        return

    cap = get_camera(0)
    rgb = read_live_frame(cap)
    box = st.empty()  # st.empty placeholder updated repeatedly without clutter

    if rgb is None:
        st.session_state.sign_label = "No camera frame"
        st.session_state.sign_hand_found = False
        st.session_state.sign_states = {}
        box.warning("No camera frame. Check webcam permission and that no other app is using the camera.")
        return

    annotated, label, states, hand_found = analyse_image(rgb, hands, mode=mode)
    st.session_state.sign_label = label
    st.session_state.sign_hand_found = hand_found
    st.session_state.sign_states = states

    box.image(annotated, caption="LIVE camera + 21 hand landmarks", use_container_width=True)
    st.markdown(f'<div class="result-box">Detected sign: {label}</div>', unsafe_allow_html=True)
    show_landmark_status(states, hand_found)


@fragment(run_every=0.15)
def live_rps_camera(hands) -> None:
    """Fast non-blocking live webcam fragment for Rock-Paper-Scissors."""
    if not st.session_state.get("live_rps_camera", True):
        st.info("Live camera paused.")
        return

    cap = get_camera(0)
    rgb = read_live_frame(cap)
    box = st.empty()

    if rgb is None:
        st.session_state.rps_user_move = None
        st.session_state.rps_hand_found = False
        st.session_state.rps_states = {}
        box.warning("No camera frame. Check webcam permission.")
        st.write("Detected: **No clear move**")
        return

    annotated, label, states, hand_found = analyse_image(rgb, hands, mode="rps")
    user_move = label if hand_found and label in RPS_MOVES else None

    st.session_state.rps_user_move = user_move
    st.session_state.rps_hand_found = hand_found
    st.session_state.rps_states = states

    box.image(annotated, caption="LIVE user camera + landmarks", use_container_width=True)
    st.write(f"Detected: **{RPS_LABEL.get(user_move, 'No clear move')}**")
    show_landmark_status(states, hand_found)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def render_sidebar() -> str:
    st.sidebar.title("CBSE Class 12 AI Practical")
    st.sidebar.subheader("Project Title")
    st.sidebar.write("**Sign Language + Live Camera Rock-Paper-Scissors**")

    st.sidebar.subheader("Student Details")
    st.sidebar.text_input("Name", key="student_name")
    st.sidebar.text_input("Class", value="XII", disabled=True)
    st.sidebar.text_input("Roll No", key="roll_no")
    st.sidebar.text_input("Subject", value="AI / CS Practical", disabled=True)
    st.sidebar.caption("Subject Code: 843")

    st.sidebar.divider()
    mode = st.sidebar.radio(
        "Detection mode",
        ["Basic signs", "A–Z alphabet"],
        help="Basic signs: Hello/Yes/No/Thank You/I Love You/A/B/C. A–Z: simple static letters.",
    )

    st.sidebar.subheader("How to position your hand")
    st.sidebar.info(
        "Use one hand. Keep it inside the camera box, well lit, not too far away. "
        "Keep fingers clearly separated. Hold still for a moment.\n\n"
        "**Rock:** closed fist • **Paper:** open palm • **Scissors:** index + middle finger.\n\n"
        "Grant webcam permission in your browser."
    )
    st.sidebar.caption("LIVE camera (OpenCV VideoCapture + st.empty); no take-photo button; no external model.")
    return mode


def render_camera_permission_probe() -> None:
    """
    Browser-side camera permission test.

    Unlike `cv2.VideoCapture(0)` (server webcam), Streamlit's `st.camera_input`
    explicitly asks the USER'S BROWSER for webcam permission. This probe does
    not replace live server video; it helps grant permission / test capture.
    """
    st.divider()
    st.subheader("Camera permission / force ask")
    st.caption("Use this if no live frame appears. Browser permission + OS permission are both required.")
    force = st.button("Force ask camera permission", type="primary", key="force_ask_camera")
    if force:
        st.session_state.show_camera_permission_probe = True
    if st.session_state.get("show_camera_permission_probe", True):
        probe = st.camera_input(
            "Allow camera permission / capture test",
            key="camera_permission_probe",
            help="Grant permission in your browser. This test frame does not replace live server camera.",
        )
        if probe is not None:
            st.success("Camera permission worked; a frame was captured.")


# ---------------------------------------------------------------------------
# Tab 1
# ---------------------------------------------------------------------------
def render_sign_language_tab(hands, detection_mode: str) -> None:
    st.subheader("Sign Language Detector — LIVE camera")
    st.write("Show a hand sign to the live webcam. MediaPipe reads 21 points; simple geometry classifies it.")

    media_mode = "alphabet" if detection_mode == "A–Z alphabet" else "basic"

    with st.container(border=True):
        st.toggle("Start live camera", key="live_sign_camera")
        st.caption("Live feed updates continuously; it does NOT take a photo.")
        live_sign_camera(hands, media_mode, "sign_preview")

    hand_found = bool(st.session_state.sign_hand_found)
    detected = st.session_state.sign_label
    states = st.session_state.sign_states or {}

    if detection_mode == "A–Z alphabet":
        st.caption("A–Z mode uses simple static shapes. J and Z need motion; some letters look alike; Unknown = unclear.")
    else:
        st.caption("Basic signs: Hello / Thank You, Yes, No, I Love You, A, B, C. Open palm can mean Hello or Thank You here.")

    render_camera_permission_probe()

    st.divider()
    st.subheader("Sentence Builder")
    sentence = " ".join(st.session_state.sentence_parts)
    st.text_area("Sentence", value=sentence, height=100, disabled=True)

    c1, c2, c3, c4 = st.columns(4)
    if c1.button("Append detected", use_container_width=True, disabled=not hand_found or detected in ("Unknown", "No hand found", "No hand found".lower())):
        st.session_state.sentence_parts.append(detected)
        st.rerun()
    if c2.button("Add space", use_container_width=True):
        st.session_state.sentence_parts.append(" ")
        st.rerun()
    if c3.button("Backspace", use_container_width=True, disabled=not st.session_state.sentence_parts):
        st.session_state.sentence_parts.pop()
        st.rerun()
    if c4.button("Clear", use_container_width=True, disabled=not st.session_state.sentence_parts):
        st.session_state.sentence_parts = []
        st.rerun()

    with st.expander("Supported basic signs + honest limitations"):
        for name, description in BASIC_SIGNS.items():
            st.write(f"**{name}:** {description}")
        st.info(
            "Not a full ASL translator. Real ASL uses handshape, location, movement, palm orientation, "
            "two hands, facial expression and grammar. J and Z need motion. Best-effort A-Z static rules."
        )


# ---------------------------------------------------------------------------
# Tab 2
# ---------------------------------------------------------------------------
def rps_outcome(user_move: str, pc_move: str) -> str:
    if user_move == pc_move:
        return "draw"
    if RPS_BEATS[user_move] == pc_move:
        return "user"
    return "pc"


def render_rps_tab(hands) -> None:
    st.subheader("Rock-Paper-Scissors vs. PC — LIVE camera")
    st.write("Show Rock / Paper / Scissors live. Press **Play Round / Capture Move**.")

    left, right = st.columns(2)

    with left:
        st.markdown('<div class="cbse-box">', unsafe_allow_html=True)
        st.markdown("### Your Live Camera")
        st.toggle("Start live camera", key="live_rps_camera")
        live_rps_camera(hands)
        st.caption("Rock = fist • Paper = open palm • Scissors = peace sign")
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        st.markdown('<div class="cbse-box">', unsafe_allow_html=True)
        st.markdown("### Computer / PC")
        last = st.session_state.last_rps
        pc_move = last["pc_move"] if last else None
        if pc_move:
            st.markdown(
                f"<div class='result-box' style='font-size:4rem;'>{RPS_EMOJI[pc_move]}<br>{RPS_LABEL[pc_move]}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.markdown("<div class='result-box' style='font-size:4rem;'>🤖<br>Waiting</div>", unsafe_allow_html=True)
            st.caption("PC chooses randomly after you press Play Round.")
        st.markdown('</div>', unsafe_allow_html=True)

    st.divider()
    user_move = st.session_state.get("rps_user_move")

    if st.button("Play Round / Capture Move", type="primary", use_container_width=True):
        if user_move not in RPS_MOVES:
            st.error("No clear hand move detected. Show a fist, open palm, or peace sign clearly.")
        else:
            pc_move = random.choice(RPS_MOVES)
            result = rps_outcome(user_move, pc_move)
            st.session_state.rps_score[result] += 1
            message = {"user": "You win!", "pc": "PC wins!", "draw": "Draw!"}[result]
            st.session_state.last_rps = {
                "user_move": user_move, "pc_move": pc_move, "result": result, "message": message
            }
            st.success(message)

    last = st.session_state.last_rps
    if last:
        st.write(
            f"Last round: You **{RPS_LABEL[last['user_move']]}** {RPS_EMOJI[last['user_move']]} | "
            f"PC **{RPS_LABEL[last['pc_move']]}** {RPS_EMOJI[last['pc_move']]} | **{last['message']}**"
        )

    score = st.session_state.rps_score
    a, b, c = st.columns(3)
    a.markdown(f"<div class='score-box'><h4>User Wins</h4><h2>{score['user']}</h2></div>", unsafe_allow_html=True)
    b.markdown(f"<div class='score-box'><h4>PC Wins</h4><h2>{score['pc']}</h2></div>", unsafe_allow_html=True)
    c.markdown(f"<div class='score-box'><h4>Draws</h4><h2>{score['draw']}</h2></div>", unsafe_allow_html=True)

    if st.button("Reset score", use_container_width=True):
        st.session_state.rps_score = {"user": 0, "pc": 0, "draw": 0}
        st.session_state.last_rps = None
        st.rerun()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="CBSE Class 12 AI Sign Language Practical",
        page_icon="✋",
        layout="wide",
    )
    st.markdown(SIMPLE_CSS, unsafe_allow_html=True)
    init_state()

    st.title("CBSE Class 12 Computer Science / AI Practical")
    st.caption("Subject Code 843 • Single-file Streamlit • LIVE camera • OpenCV + MediaPipe • No external model downloads")
    st.markdown(
        "**Project:** Sign Language Alphabet Recognition + Live Camera Rock-Paper-Scissors vs. Computer. "
        "Clean, lightweight, fast, rule-based for school laptops."
    )

    if cv2 is None:
        st.error(f"OpenCV (`cv2`) is not installed. Run `pip install opencv-python`. Details: {CV2_IMPORT_ERROR}")
    if mp is None:
        st.error(f"MediaPipe is not installed. Run `pip install mediapipe`. Details: {MP_IMPORT_ERROR}")

    detection_mode = render_sidebar()
    hands = load_hand_detector()
    if mp is not None and hands is None:
        detail = MP_DETECTOR_ERROR or "unknown MediaPipe Tasks error"
        st.error(
            "MediaPipe is installed, but `HandLandmarker` could not start. "
            "Check that `hand_landmarker.task` is pushed beside `app.py`, "
            "or check the Streamlit logs. "
            f"Details: {detail}"
        )

    tab1, tab2 = st.tabs(["Sign Language Detector", "Rock-Paper-Scissors vs. PC"])
    with tab1:
        render_sign_language_tab(hands, detection_mode)
    with tab2:
        render_rps_tab(hands)

    st.divider()
    st.caption(
        "CBSE practical demo • LIVE webcam (not take photo) • good lighting, one hand, plain background, hold still • "
        "Rule-based MediaPipe landmarks; not a full ASL translator."
    )


if __name__ == "__main__":
    main()
