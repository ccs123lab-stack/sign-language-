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
            max_num_hands=1,
            model_complexity=0,
            min_detection_confidence=0.55,
            min_tracking_confidence=0.55,
        )

    def recv(self, frame):
        # `av` is imported here so diagnostic rendering still works if absent.
        import numpy as np

        # Use MediaPipe's own drawing utilities; no direct OpenCV import needed.
        image = frame.to_ndarray(format="rgb24")

        with self.hands_lock:
            result = self.detector.process(image)

        if result.multi_hand_landmarks:
            hand = result.multi_hand_landmarks[0]
            label = classify_pose(hand)

            try:
                mp_draw.draw_landmarks(
                    image,
                    hand,
                    mp_hands.HAND_CONNECTIONS,
                )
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
    st.subheader("Live camera detection")
    st.markdown(
        "**To start:** Select **START** below. Your browser will then ask "
        "for camera permission; choose **Allow**. This demo requests video "
        "only, not audio."
    )
    st.caption(
        "Camera access requires HTTPS (or localhost). If you previously "
        "blocked access, open this site's browser permissions, allow the "
        "camera, then reload the page."
    )
    st.caption(
        "For hosted deployments, configure a TURN relay if the camera is "
        "allowed but the video does not connect. See README.md for setup."
    )

    if webrtc_streamer is None:
        st.error("Streamlit-WebRTC could not be imported.")
        st.code(WEBRTC_IMPORT_ERROR)
    elif mp_hands is None or mp_draw is None:
        st.error("MediaPipe `solutions.hands` could not be loaded.")
        st.code(MP_IMPORT_ERROR or "No MediaPipe Hands module")
    elif PYARROW_IMPORT_ERROR:
        st.error("PyArrow could not be imported; Streamlit custom components need it.")
        st.code(PYARROW_IMPORT_ERROR)
    else:
        try:
            webrtc_streamer(
                key="handtalk-live",
                video_processor_factory=HandTalkProcessor,
                media_stream_constraints={"video": True, "audio": False},
                rtc_configuration=get_rtc_configuration(),
                async_processing=True,
            )
        except Exception as exc:
            st.error(f"Camera component failed to start: {type(exc).__name__}: {exc}")
            st.exception(exc)
            print(traceback.format_exc())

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
