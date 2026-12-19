import os
import sys
import threading
import traceback

import streamlit as st

st.set_page_config(
    page_title="HandTalk | Class XII AI Project",
    page_icon="🤟",
    layout="wide",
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

# ------------------------- Safe optional imports -----------------------------
# Render diagnostics instead of replacing the whole app with Streamlit's
# generic "Oh no / Error running app" page when a dependency is incompatible.
MP_IMPORT_ERROR = ""
try:
    import mediapipe as mp
except Exception as exc:  # pragma: no cover
    mp = None
    MP_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"
    print(traceback.format_exc())

WEBRTC_IMPORT_ERROR = ""
try:
    from streamlit_webrtc import VideoProcessorBase, webrtc_streamer
except Exception as exc:  # pragma: no cover
    VideoProcessorBase = object
    webrtc_streamer = None
    WEBRTC_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"
    print(traceback.format_exc())

CV2_IMPORT_ERROR = ""
try:
    import cv2  # noqa: F401
except Exception as exc:  # pragma: no cover
    CV2_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

PYARROW_IMPORT_ERROR = ""
try:
    import pyarrow  # noqa: F401
except Exception as exc:  # pragma: no cover
    PYARROW_IMPORT_ERROR = f"{type(exc).__name__}: {exc}"

try:
    mp_hands = mp.solutions.hands if mp is not None else None
    mp_draw = mp.solutions.drawing_utils if mp is not None else None
except Exception as exc:  # pragma: no cover
    mp_hands = None
    mp_draw = None
    MP_IMPORT_ERROR = MP_IMPORT_ERROR or f"{type(exc).__name__}: {exc}"
    print(traceback.format_exc())

# ------------------------- Sign classification -------------------------------

def classify_pose(hand):
    """Simple geometric rules; this is not a trained ML classifier."""
    p = hand.landmark

    index_up = p[8].y < p[6].y
    middle_up = p[12].y < p[10].y
    ring_up = p[16].y < p[14].y
    little_up = p[20].y < p[18].y

    palm_width = abs(p[5].x - p[17].x) + 1e-6
    thumb_extended = (
        (p[4].x - p[2].x) ** 2 + (p[4].y - p[2].y) ** 2
    ) ** 0.5 > 0.55 * palm_width

    count = sum((index_up, middle_up, ring_up, little_up))

    if (
        middle_up
        and ring_up
        and little_up
        and (p[4].x - p[8].x) ** 2 + (p[4].y - p[8].y) ** 2
        < (0.35 * palm_width) ** 2
    ):
        return "OK SIGN"
    if thumb_extended and index_up and little_up and not middle_up and not ring_up:
        return "I LOVE YOU"
    if thumb_extended and little_up and not index_up and not middle_up and not ring_up:
        return "CALL ME"
    if index_up and little_up and not middle_up and not ring_up:
        return "ROCK SIGN"
    if count == 0 and thumb_extended and p[4].y < p[3].y:
        return "THUMBS UP"
    if count == 0 and thumb_extended and p[4].y > p[3].y:
        return "THUMBS DOWN"
    if count == 4:
        return "OPEN PALM" if thumb_extended else "FOUR FINGERS"
    if index_up and middle_up and not ring_up and not little_up:
        return "PEACE POSE"
    if index_up and not middle_up and not ring_up and not little_up:
        return "POINTING"
    if count == 0 and thumb_extended:
        return "THUMB OUT"
    if count == 0:
        return "FIST"
    if count == 3:
        return "THREE FINGERS"
    return "HAND DETECTED"


def classify_naruto_seal(hands):
    """Recognize the two-hand Tiger seal; other seals need trained examples."""
    if len(hands) != 2:
        return None

    def has_tiger_finger_shape(hand):
        p = hand.landmark
        return (
            p[8].y < p[6].y
            and p[12].y < p[10].y
            and p[16].y >= p[14].y
            and p[20].y >= p[18].y
        )

    if all(has_tiger_finger_shape(hand) for hand in hands):
        return "NARUTO TIGER HAND SEAL"
    return "TWO-HAND POSE DETECTED"


def process_camera_image(image_bytes):
    """Process one browser-captured image and return its annotated image and label."""
    import numpy as np
    from PIL import Image

    source = Image.open(image_bytes).convert("RGB")
    image = np.array(source)

    if mp_hands is None or mp_draw is None:
        return source, "MediaPipe unavailable"

    with mp_hands.Hands(
        static_image_mode=True,
        max_num_hands=2,
        model_complexity=0,
        min_detection_confidence=0.55,
    ) as hands:
        result = hands.process(image)

    if not result.multi_hand_landmarks:
        return Image.fromarray(image), "No hand detected"

    detected_hands = result.multi_hand_landmarks
    label = classify_naruto_seal(detected_hands)
    if label is None:
        label = classify_pose(detected_hands[0])
    for hand in detected_hands:
        mp_draw.draw_landmarks(image, hand, mp_hands.HAND_CONNECTIONS)
    return Image.fromarray(image), label


def get_rtc_configuration():
    """Build ICE settings, adding a TURN relay when credentials are configured."""
    ice_servers = [{"urls": ["stun:stun.l.google.com:19302"]}]
    turn_urls = [
        url.strip()
        for url in os.environ.get("WEBRTC_TURN_URLS", "").split(",")
        if url.strip()
    ]
    turn_username = os.environ.get("WEBRTC_TURN_USERNAME", "")
    turn_credential = os.environ.get("WEBRTC_TURN_CREDENTIAL", "")

    if turn_urls or turn_username or turn_credential:
        if not turn_urls or not turn_username or not turn_credential:
            raise ValueError(
                "Set WEBRTC_TURN_URLS, WEBRTC_TURN_USERNAME, and "
                "WEBRTC_TURN_CREDENTIAL together."
            )
        ice_servers.append(
            {
                "urls": turn_urls,
                "username": turn_username,
                "credential": turn_credential,
            }
        )

    return {"iceServers": ice_servers}


class HandTalkProcessor(VideoProcessorBase):
    def __init__(self):
        self.hands_lock = threading.Lock()
        self.detector = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            model_complexity=0,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.55,
        )

    def recv(self, frame):
        import numpy as np

        image = frame.to_ndarray(format="rgb24")

        with self.hands_lock:
            result = self.detector.process(image)

        detected_hands = result.multi_hand_landmarks or []
        if detected_hands:
            label = classify_naruto_seal(detected_hands)
            if label is None:
                label = classify_pose(detected_hands[0])

            try:
                for hand in detected_hands:
                    mp_draw.draw_landmarks(image, hand, mp_hands.HAND_CONNECTIONS)
            except Exception as exc:
                print(f"Could not draw landmarks: {exc}")

            # Draw a small label using Pillow, avoiding cv2 and libGL.
            try:
                from PIL import Image, ImageDraw

                pil_image = Image.fromarray(image)
                draw = ImageDraw.Draw(pil_image)
                draw.rounded_rectangle((8, 8, 260, 48), radius=7, fill=(30, 30, 30))
                draw.text((18, 19), label, fill=(255, 255, 255))
                image = np.asarray(pil_image)
            except Exception:
                pass

        import av

        return av.VideoFrame.from_ndarray(image, format="rgb24")


# ------------------------------ Main app ------------------------------------
try:
    st.subheader("Camera detection")
    st.markdown("Choose live detection or capture a photo. Resize the preview as needed.")
    st.caption(
        "Camera access requires HTTPS (or localhost). If you previously "
        "blocked access, open this site's browser permissions, allow the "
        "camera, then reload the page."
    )

    if mp_hands is None or mp_draw is None:
        st.error("MediaPipe `solutions.hands` could not be loaded.")
        st.code(MP_IMPORT_ERROR or "No MediaPipe Hands module")
    elif PYARROW_IMPORT_ERROR:
        st.error("PyArrow could not be imported; Streamlit custom components need it.")
        st.code(PYARROW_IMPORT_ERROR)
    else:
        try:
            camera_mode = st.radio(
                "Camera mode",
                ("Live camera", "Take photo"),
                horizontal=True,
            )
            preview_width = st.slider(
                "Camera preview width",
                min_value=320,
                max_value=960,
                value=560,
                step=40,
                help="Adjust the width of the camera and result preview.",
            )
            camera_column, _ = st.columns(
                [preview_width, 1000 - preview_width],
                gap="medium",
            )
            with camera_column:
                if camera_mode == "Live camera":
                    if webrtc_streamer is None:
                        st.error("Streamlit-WebRTC could not be imported.")
                        st.code(WEBRTC_IMPORT_ERROR)
                    else:
                        st.markdown(
                            "Select **START** and allow camera access in your browser."
                        )
                        webrtc_streamer(
                            key="handtalk-live",
                            video_processor_factory=HandTalkProcessor,
                            media_stream_constraints={
                                "video": {
                                    "width": {"ideal": 640, "max": 960},
                                    "height": {"ideal": 480, "max": 720},
                                    "frameRate": {"ideal": 15, "max": 20},
                                    "facingMode": {"ideal": "user"},
                                },
                                "audio": False,
                            },
                            rtc_configuration=get_rtc_configuration(),
                            async_processing=True,
                        )
                else:
                    camera_image = st.camera_input("Capture hand pose")
                    if camera_image is not None:
                        annotated_image, label = process_camera_image(camera_image)
                        st.image(annotated_image, use_container_width=True)
                        st.success(f"Detected pose: **{label}**")
        except Exception as exc:
            st.error(f"Camera mode failed: {type(exc).__name__}: {exc}")
            st.exception(exc)
            print(traceback.format_exc())

    with st.expander("Supported demonstration poses"):
        st.markdown(
            "- Open palm\n"
            "- Four fingers\n"
            "- Peace pose\n"
            "- Pointing\n"
            "- Thumbs up / thumbs down\n"
            "- OK sign\n"
            "- Rock sign\n"
            "- I love you / call me\n"
            "- Fist\n"
            "- Three fingers\n"
            "- Naruto Tiger hand seal (both hands)\n"
            "- Other two-hand pose"
        )

    with st.expander("How it works"):
        st.markdown(
            "1. Choose live camera or take-photo mode.\n"
            "2. MediaPipe detects up to two hands and their landmarks.\n"
            "3. Simple landmark-position rules estimate finger poses.\n"
            "4. A matching pose label is displayed with the hand landmarks."
        )

    with st.expander("Limitations and privacy"):
        st.markdown(
            "- This uses rule-based pose recognition, not a trained model.\n"
            "- Lighting, camera angle and hand orientation affect results.\n"
            "- The Naruto demo currently recognizes the Tiger seal only; other "
            "two-hand poses are reported generically.\n"
            "- It does not translate complete signs, words or sentences.\n"
            "- The application does not intentionally save camera frames."
        )

    with st.expander("Runtime diagnostics"):
        versions = {
            "python": sys.version,
            "streamlit": getattr(st, "__version__", "unknown"),
            "mediapipe": getattr(mp, "__version__", None) if mp is not None else None,
            "mediapipe_error": MP_IMPORT_ERROR or None,
            "streamlit_webrtc_error": WEBRTC_IMPORT_ERROR or None,
            "opencv_error": CV2_IMPORT_ERROR or None,
            "pyarrow_error": PYARROW_IMPORT_ERROR or None,
            "turn_configured": bool(os.environ.get("WEBRTC_TURN_URLS")),
            "mode": os.environ.get("STREAMLIT_RUNTIME_ENV", ""),
        }
        try:
            import pyarrow

            versions["pyarrow"] = pyarrow.__version__
        except Exception:
            pass
        try:
            import numpy as np

            versions["numpy"] = np.__version__
        except Exception:
            pass
        st.json(versions)

    st.caption("Python • Streamlit • Streamlit-WebRTC • MediaPipe")

except Exception as exc:
    # Last-resort readable error instead of Streamlit's blank generic page.
    st.error(f"Application error: {type(exc).__name__}: {exc}")
    st.exception(exc)
    st.code(traceback.format_exc())
    print(traceback.format_exc())
