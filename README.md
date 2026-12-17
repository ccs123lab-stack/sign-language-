# HandTalk Streamlit deployment fix

## Critical: select Python 3.12 in Streamlit Cloud
The supplied logs show Python 3.14.10. `mediapipe==0.10.21` does not provide
a wheel for Python 3.14; its available CPython wheels include 3.9–3.12.
`runtime.txt` does not select the Python version on Streamlit Community Cloud.

For an existing app, Streamlit requires deleting and redeploying to change
the Python version:
1. Save your app's repository, branch, entrypoint and any secrets.
2. Delete the existing app from the Streamlit Community Cloud dashboard.
3. Create the app again using the same repository, branch and `app.py` entrypoint.
4. Open Advanced settings and select Python 3.12 before deploying.
5. Keep `app.py`, `requirements.txt`, and `packages.txt` in the repository root.

`packages.txt` installs Linux libraries used by native computer-vision dependencies.
The app does not directly import cv2; it uses MediaPipe landmark detection.

## Camera modes
Open the app directly at its HTTPS URL (or use `localhost` during local
development). Choose **Live camera** to stream video, or **Take photo** to
capture one image for detection. Allow camera access when the browser asks;
live mode requests video only, not audio. Use the **Camera preview width**
slider to resize the camera area. If access was previously blocked, change
the site's camera permission in browser settings and reload the app.

Live mode uses WebRTC. For hosted deployments such as Codespaces, STUN alone
may not establish a connection through the browser's network. If live video
does not connect, configure a TURN relay by setting these environment
variables before starting the app:

```sh
export WEBRTC_TURN_URLS="turn:your-turn-host:3478?transport=udp"
export WEBRTC_TURN_USERNAME="your-turn-username"
export WEBRTC_TURN_CREDENTIAL="your-turn-credential"
.venv/bin/streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

`WEBRTC_TURN_URLS` may contain comma-separated `turn:`/`turns:` URLs. Obtain
the relay URL and credentials from a TURN provider; do not commit credentials
to the repository. If any TURN variable is set, all three are required.

The app recognizes a small set of rule-based static poses and the Naruto Tiger
hand seal when both hands match a simple finger pattern. Other two-hand seals
are not individually recognized. This is not a complete ISL/ASL translator.
