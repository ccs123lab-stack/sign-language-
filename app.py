import threading

import av
import mediapipe as mp
import streamlit as st
from streamlit_webrtc import VideoProcessorBase, webrtc_streamer


st.set_page_config(
    page_title="HandTalk | Class XII AI Project",
    page_icon="🤟",
    layout="centered",
)

st.title("🤟 HandTalk")
st.caption("Sign Gesture Detection | CBSE Class XII Artificial Intelligence")
st.write(
    "A student-built computer-vision demonstration that detects a hand "
    "and classifies a few simple static hand poses."
)

st.info(
    "Educational prototype only. This is not a complete Indian Sign Language "
    "(ISL) or ASL translator. Real sign languages also use movement, orientation, "
    "facial expressions and context."
)

mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils


def classify_pose(hand):
    """Simple geometric rules; this is not a trained ML classifier."""
    p = hand.landmark

    index_up = p[8].y < p[6].y
    middle_up = p[12].y < p[10].y
    ring_up = p[16].y < p[14].y
    little_up = p[20].y < p[18].y

    palm_width = abs(p[5].x - p[17].x) + 1e-6
    thumb_out = abs(p[4].x - p[2].x) > 0.55 * palm_width

    count = sum((index_up, middle_up, ring_up, little_up))

    if count == 4:
        return "OPEN PALM"
    if index_up and middle_up and not ring_up and not little_up:
        return "PEACE POSE"
    if index_up and not middle_up and not ring_up and not little_up:
        return "POINTING"
    if count == 0 and thumb_out:
        return "THUMB OUT"
    if count == 0:
        return "FIST"
    if count == 3:
        return "THREE FINGERS"
    return "HAND DETECTED"


class HandTalkProcessor(VideoProcessorBase):
    def __init__(self):
        self.hands_lock = threading.Lock()
        self.detector = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.55,
        )

    def recv(self, frame: av.VideoFrame) -> av.VideoFrame:
        # Use MediaPipe's own drawing utilities; no OpenCV import is needed.
        image = frame.to_ndarray(format="rgb24")

        with self.hands_lock:
            result = self.detector.process(image)

        if result.multi_hand_landmarks:
            hand = result.multi_hand_landmarks[0]
            label = classify_pose(hand)

            mp_draw.draw_landmarks(
                image,
                hand,
                mp_hands.HAND_CONNECTIONS,
            )

            # Draw a small label using Pillow, avoiding cv2 and libGL.
            try:
                from PIL import Image, ImageDraw
                pil_image = Image.fromarray(image)
                draw = ImageDraw.Draw(pil_image)
                draw.rounded_rectangle((8, 8, 260, 48), radius=7, fill=(30, 30, 30))
                draw.text((18, 19), label, fill=(255, 255, 255))
                image = __import__("numpy").asarray(pil_image)
            except Exception:
                pass

        return av.VideoFrame.from_ndarray(image, format="rgb24")


st.subheader("Live camera detection")
st.write("Press START and allow camera permission in your browser.")

webrtc_streamer(
    key="handtalk-live",
    video_processor_factory=HandTalkProcessor,
    media_stream_constraints={"video": True, "audio": False},
    rtc_configuration={
        "iceServers": [{"urls": ["stun:stun.l.google.com:19302"]}]
    },
    async_processing=True,
)

with st.expander("Supported demonstration poses"):
    st.markdown(
        "- Open palm\n"
        "- Peace pose\n"
        "- Pointing\n"
        "- Thumb out\n"
        "- Fist\n"
        "- Three fingers\n"
        "- Hand detected (other poses)"
    )

with st.expander("How it works"):
    st.markdown(
        "1. The browser streams camera frames through WebRTC.\n"
        "2. MediaPipe detects hand landmarks.\n"
        "3. Simple landmark-position rules estimate extended fingers.\n"
        "4. A matching pose label is displayed with the hand landmarks."
    )

with st.expander("Limitations and privacy"):
    st.markdown(
        "- This uses rule-based pose recognition, not a trained model.\n"
        "- Lighting, camera angle and hand orientation affect results.\n"
        "- It does not translate complete signs, words or sentences.\n"
        "- The application does not intentionally save camera frames."
    )

st.caption("Python • Streamlit • Streamlit-WebRTC • MediaPipe")
