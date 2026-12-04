"""
Sign Language Studio — a clean, single-file Streamlit app.

Run locally:
    pip install -r requirements.txt
    streamlit run app.py

Features
--------
- A starter American Sign Language (ASL) reference.
- A camera view.
- Rock / Paper / Scissors vs. the computer, played with hand shapes:
    rock      = closed fist
    paper     = open palm
    scissors  = index + middle finger ("peace" sign)

Hand detection uses MediaPipe when it is installed; the rest of the app works
without it. A camera image processor is NOT a sign-language translator.
"""

import random

import numpy as np
import streamlit as st

# ----------------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Sign Language Studio",
    page_icon="🤟",
    layout="wide",
)

# ----------------------------------------------------------------------------
# ASL starter reference
# ----------------------------------------------------------------------------
SIGNS = {
    "HELLO": {
        "category": "Everyday",
        "description": "Hold a flat hand near your forehead, then move it outward in a small greeting.",
    },
    "THANK YOU": {
        "category": "Everyday",
        "description": "Touch the fingertips of a flat hand to your chin, then move the hand forward and down.",
    },
    "PLEASE": {
        "category": "Everyday",
        "description": "Place a flat hand on your chest and move it in a small circle.",
    },
    "YES": {
        "category": "Conversation",
        "description": "Make a fist and nod it up and down.",
    },
    "NO": {
        "category": "Conversation",
        "description": "Extend your index and middle fingers, then bring them down to meet your thumb.",
    },
    "HELP": {
        "category": "Conversation",
        "description": "Place a closed fist on your open, upturned palm and lift both hands together.",
    },
    "SORRY": {
        "category": "Feelings",
        "description": "Make a fist and move it in a small circle over the center of your chest.",
    },
    "LOVE": {
        "category": "Feelings",
        "description": "Cross both arms over your chest, with hands in loose fists.",
    },
}

# ----------------------------------------------------------------------------
# Rock / Paper / Scissors
# ----------------------------------------------------------------------------
MOVES = ["rock", "paper", "scissors"]
MOVE_EMOJI = {"rock": "✊", "paper": "✋", "scissors": "✌️"}
MOVE_HINT = {
    "rock": "closed fist",
    "paper": "open palm",
    "scissors": "index + middle finger",
}
# wins[a] = move that `a` beats
BEATS = {"rock": "scissors", "paper": "rock", "scissors": "paper"}


def load_cv2():
    try:
        import cv2

        return cv2
    except Exception:
        return None


def load_mediapipe():
    try:
        import mediapipe as mp

        return mp
    except Exception:
        return None


def classify_hand(cv2, mp, image_bgr):
    """Return 'rock' | 'paper' | 'scissors' | None for a single hand."""
    if cv2 is None or mp is None or image_bgr is None:
        return None

    hands = mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=1,
        min_detection_confidence=0.5,
    )
    try:
        rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        result = hands.process(rgb)
    finally:
        hands.close()

    if not result.multi_hand_landmarks:
        return None

    lm = result.multi_hand_landmarks[0].landmark

    def extended(tip, pip):
        # finger straight out if tip is higher (smaller y) than its knuckle
        return lm[tip].y < lm[pip].y

    # thumb: straight out if tip is clearly outside the palm horizontally
    thumb = abs(lm[4].x - lm[3].x) > abs(lm[3].x - lm[2].x) * 1.2
    index = extended(8, 6)
    middle = extended(12, 10)
    ring = extended(16, 14)
    pinky = extended(20, 18)

    fingers = int(index) + int(middle) + int(ring) + int(pinky)

    if fingers == 0 and not thumb:
        return "rock"            # closed fist
    if fingers >= 3 or (fingers >= 2 and thumb and pinky):
        return "paper"           # open palm
    if index and middle and not ring and not pinky:
        return "scissors"        # peace sign
    if fingers == 0:
        return "rock"
    if fingers <= 1:
        return "rock"
    return "scissors"


def outcome(player, computer):
    if player == computer:
        return "Tie"
    return "You win!" if BEATS[player] == computer else "Computer wins"


def rps_game(cv2, mp):
    st.subheader("🪨 Rock · 📄 Paper · ✂️ Scissors — vs. computer")
    st.caption(
        "Make a hand shape in the camera box, then press **Play**. "
        "rock = ✊ fist · paper = ✋ open palm · scissors = ✌️ two fingers."
    )

    if "rps_score" not in st.session_state:
        st.session_state.rps_score = {"You": 0, "Computer": 0, "Tie": 0}

    with st.container(border=True):
        shot = st.camera_input("Show your hand", key="rps_camera")

        detected = None
        if shot is not None and cv2 is not None:
            data = np.frombuffer(shot.getvalue(), dtype=np.uint8)
            image = cv2.imdecode(data, cv2.IMREAD_COLOR)
            detected = classify_hand(cv2, mp, image)

        if mp is None:
            st.warning(
                "MediaPipe isn't installed, so hand-shape detection is off. "
                "Pick your move below. Install `mediapipe` for camera play."
            )
        elif shot is not None:
            st.write(
                "Detected move:",
                f"**{MOVE_EMOJI.get(detected, '?')} {detected or 'no hand found'}**",
            )

        # manual fallback / override — always fast and reliable
        manual = st.radio(
            "Your move",
            MOVES,
            horizontal=True,
            index=MOVES.index(detected) if detected in MOVES else 0,
            format_func=lambda m: f"{MOVE_EMOJI[m]} {m.capitalize()}",
            key="rps_manual",
        )

        player_move = detected if detected in MOVES else manual

        if st.button("▶ Play", type="primary", key="rps_play"):
            computer_move = random.choice(MOVES)
            result = outcome(player_move, computer_move)

            st.session_state.rps_score[
                "Tie" if result == "Tie" else ("You" if result == "You win!" else "Computer")
            ] += 1

            c1, c2, c3 = st.columns(3)
            c1.metric("You", f"{MOVE_EMOJI[player_move]} {player_move}")
            c2.metric("Computer", f"{MOVE_EMOJI[computer_move]} {computer_move}")
            c3.metric("Result", result)

            s = st.session_state.rps_score
            st.caption(f"Score — You {s['You']} · Computer {s['Computer']} · Tie {s['Tie']}")
            if st.button("Reset score", key="rps_reset"):
                st.session_state.rps_score = {"You": 0, "Computer": 0, "Tie": 0}
                st.rerun()


# ----------------------------------------------------------------------------
# App
# ----------------------------------------------------------------------------
def main():
    cv2 = load_cv2()
    mp = load_mediapipe()

    st.title("🤟 Sign Language Studio")
    st.caption("Learn signs, use the camera, and play rock–paper–scissors.")

    if cv2 is None:
        st.error("OpenCV isn't installed. `pip install opencv-python-headless`.")

    # Fast progress bar on the left (sidebar).
    s = st.session_state.get("rps_score", {"You": 0, "Computer": 0, "Tie": 0})
    total = s["You"] + s["Computer"] + s["Tie"]
    progress = (s["You"] / total) if total else 0.0
    st.sidebar.progress(progress, text=f"Win rate {round(progress * 100)}%")
    st.sidebar.caption(f"You {s['You']} · Computer {s['Computer']} · Tie {s['Tie']}")

    page = st.radio(
        "Section",
        ["Signs", "Rock · Paper · Scissors"],
        horizontal=True,
    )

    if page == "Signs":
        st.subheader("ASL starter signs")
        st.info("ASL is a full language with its own grammar; this is a tiny starter set.")
        category = st.selectbox(
            "Topic", ["All"] + sorted({s["category"] for s in SIGNS.values()})
        )
        for name, info in SIGNS.items():
            if category != "All" and info["category"] != category:
                continue
            with st.container(border=True):
                st.markdown(f"**{name}** · _{info['category']}_")
                st.write(info["description"])
    else:
        rps_game(cv2, mp)


if __name__ == "__main__":
    main()
