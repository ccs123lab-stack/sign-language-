# Sign Language Studio

A clean, single-file Streamlit app.

```bash
pip install -r requirements.txt
streamlit run app.py
```

## What's inside
- **Signs**: a starter set of American Sign Language signs.
- **Rock · Paper · Scissors**: play against the computer with your camera.
  - rock = closed fist ✊
  - paper = open palm ✋
  - scissors = index + middle finger ✌️
  - Hand-shape detection uses MediaPipe when installed; a manual fallback is always available.

A camera image processor is **not** a sign-language translator.

## Deploy on Streamlit Community Cloud
Point it at this repo with main file `app.py`. `requirements.txt` lists the dependencies.
