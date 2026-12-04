# CBSE Class 12 AI Practical — Sign Language + Rock-Paper-Scissors

Single-file, lightweight Streamlit app. **Subject Code 843**. **LIVE camera** (OpenCV `VideoCapture` + `st.empty` + `st.fragment`); **not take photo**. No external `.h5` / `.pkl` model downloads.

```bash
pip install streamlit opencv-python mediapipe numpy pillow
streamlit run app.py
```

Local URL: **http://localhost:8501**

## What's inside
- **Sign Language Detector**: live webcam, MediaPipe 21 hand landmarks, basic signs + best-effort A-Z, Sentence Builder.
- **Rock-Paper-Scissors vs. PC**: live camera, rock=fist, paper=open palm, scissors=peace sign; PC random; scoreboard; Play Round / Capture Move.
- `PRACTICAL_FILE_SYNOPSIS.md`: CBSE synopsis + 5 viva questions.

Grant webcam permission. One hand, good lighting, plain background, hold still. Not a full ASL translator; J/Z need motion.

## Deploy on Streamlit Community Cloud
`app.py`, branch `main`, `requirements.txt`. On Linux add `packages.txt` with `libgl1` + `libglib2.0-0` if needed.
