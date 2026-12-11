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

## Camera access
Open the app directly at its HTTPS URL (or use `localhost` during local
development). Select **START** in the live camera component and choose
**Allow** when the browser asks for camera access. The app requests video
only, not audio. If access was previously blocked, change the site's camera
permission in the browser settings and reload the app.

This is a rule-based static-pose classroom demo, not a complete ISL/ASL translator.
