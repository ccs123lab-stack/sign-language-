import streamlit as st
import cv2
import numpy as np

st.set_page_config(
    page_title="CBSE AI Lab Explorer",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background: linear-gradient(135deg, #0f172a 0%, #111827 30%, #1e293b 100%);
        color: #e5e7eb;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    .main-title {
        font-size: 3rem;
        font-weight: 800;
        color: #f8fafc;
        letter-spacing: -0.04em;
        margin-bottom: 0.2rem;
    }

    .sub-title {
        font-size: 1.05rem;
        color: #cbd5e1;
        margin-bottom: 1.5rem;
    }

    .glass-card {
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 18px;
        padding: 1.25rem 1.4rem;
        box-shadow: 0 12px 30px rgba(15, 23, 42, 0.35);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        margin-bottom: 1rem;
    }

    .hero-panel {
        background: linear-gradient(135deg, rgba(37, 99, 235, 0.22), rgba(14, 165, 233, 0.1));
        border: 1px solid rgba(96, 165, 250, 0.35);
        border-radius: 22px;
        padding: 1.4rem;
        margin-bottom: 1.2rem;
    }

    .metric-box {
        background: linear-gradient(180deg, rgba(15, 23, 42, 0.8), rgba(30, 41, 59, 0.75));
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 10px 25px rgba(15, 23, 42, 0.25);
        min-height: 130px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }

    .metric-box h4 {
        color: #93c5fd;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }

    .metric-box h3 {
        color: #f8fafc;
        font-size: 2rem;
        margin: 0;
    }

    .section-title {
        font-size: 1.6rem;
        font-weight: 700;
        color: #f8fafc;
        margin-bottom: 0.5rem;
    }

    .pill {
        display: inline-block;
        background: rgba(59, 130, 246, 0.15);
        color: #bfdbfe;
        border: 1px solid rgba(96, 165, 250, 0.3);
        border-radius: 999px;
        padding: 0.45rem 0.9rem;
        font-size: 0.82rem;
        font-weight: 600;
        margin-bottom: 0.9rem;
    }

    .stSelectbox > div > div,
    .stTextInput > div > div,
    .stTextArea > div > div,
    .stFileUploader > div {
        background: rgba(15, 23, 42, 0.75);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 12px;
        color: #e2e8f0;
    }

    .stButton > button {
        background: linear-gradient(135deg, #2563eb, #06b6d4);
        color: white;
        border: none;
        border-radius: 12px;
        padding: 0.7rem 1.5rem;
        font-weight: 700;
        box-shadow: 0 10px 20px rgba(37, 99, 235, 0.35);
    }

    .stButton > button:hover {
        background: linear-gradient(135deg, #1d4ed8, #0ea5e9);
        color: white;
    }

    h1, h2, h3, h4, p {
        color: #e2e8f0;
    }
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown("""
<div style="text-align:center; padding-top:10px;">
    <div style="width:72px; height:72px; border-radius:18px; background:linear-gradient(135deg,#2563eb,#06b6d4); display:inline-flex; align-items:center; justify-content:center; font-size:2rem; box-shadow: 0 10px 30px rgba(37,99,235,0.35);">🤖</div>
</div>
""", unsafe_allow_html=True)

st.sidebar.title("AI Lab Dashboard")
st.sidebar.markdown("**CBSE Class 12 (Code 417)**")
st.sidebar.markdown("---")

app_mode = st.sidebar.radio(
    "Select AI Domain Module:",
    [
        "🏠 Home & Overview",
        "📷 Computer Vision: Gesture RPS Game",
        "✍️ NLP: Text Processing Pipeline"
    ]
)

if app_mode == "🏠 Home & Overview":
    st.markdown('<div class="main-title">CBSE Class 12 AI Curriculum App</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Interactive learning portal for Computer Vision and Natural Language Processing</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="hero-panel">
        <div class="pill">AI Exploration Hub</div>
        <div style="font-size:1.15rem; color:#e2e8f0; line-height:1.7;">
            Explore key AI concepts through hands-on, visual activities that connect textbook theory with practical understanding.
        </div>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        <div class="glass-card">
            <div class="section-title">👁️ Unit 3: Computer Vision</div>
            <p>Learn image processing, grayscale conversion, thresholding, edge analysis, and feature extraction in a visual environment.</p>
            <ul>
                <li><strong>Concepts:</strong> RGB conversion, thresholding, edge detection, contour understanding.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="glass-card">
            <div class="section-title">🔤 Unit 4: Natural Language Processing</div>
            <p>Break down human language into tokens and mathematical patterns used in real AI text-processing systems.</p>
            <ul>
                <li><strong>Concepts:</strong> tokenization, stop-word removal, stemming, frequency analysis.</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.info("💡 Expand the sidebar to switch between the CV and NLP modules.")

elif app_mode == "📷 Computer Vision: Gesture RPS Game":
    st.markdown('<div class="main-title">Computer Vision Interaction Hub</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Simulating gesture recognition and pixel-level image analysis with OpenCV.</div>', unsafe_allow_html=True)

    cv_task = st.selectbox("Select CV Sub-Task:", ["Rock-Paper-Scissors Camera Analyzer", "Image Filter & Processing Sandbox"])

    if cv_task == "Rock-Paper-Scissors Camera Analyzer":
        st.markdown('<div class="section-title">✊✋✌️ Hand Sign Detection Simulator</div>', unsafe_allow_html=True)
        st.caption("Class 12 AI concept: image-based classification using pixel intensity and geometric shape analysis.")

        img_file = st.camera_input("Capture your hand sign (Rock, Paper, or Scissors):")

        if img_file is not None:
            file_bytes = np.asarray(bytearray(img_file.read()), dtype=np.uint8)
            opencv_img = cv2.imdecode(file_bytes, 1)

            gray = cv2.cvtColor(opencv_img, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 127, 255, cv2.THRESH_BINARY_INV)
            white_pixels = np.sum(thresh == 255)

            if white_pixels < 30000:
                detected_sign = "Rock ✊"
                ai_choice = "Paper ✋"
                result = "AI wins! Paper covers Rock."
            elif white_pixels < 75000:
                detected_sign = "Scissors ✌️"
                ai_choice = "Rock ✊"
                result = "AI wins! Rock smashes Scissors."
            else:
                detected_sign = "Paper ✋"
                ai_choice = "Scissors ✌️"
                result = "AI wins! Scissors cuts Paper."

            c1, c2, c3 = st.columns(3)
            with c1:
                st.markdown(f'''
                <div class="metric-box">
                    <h4>Your Detected Sign</h4>
                    <h3>{detected_sign}</h3>
                </div>
                ''', unsafe_allow_html=True)
            with c2:
                st.markdown(f'''
                <div class="metric-box">
                    <h4>AI Move Prediction</h4>
                    <h3>{ai_choice}</h3>
                </div>
                ''', unsafe_allow_html=True)
            with c3:
                st.markdown(f'''
                <div class="metric-box">
                    <h4>Round Outcome</h4>
                    <h3 style="font-size:1.2rem;">{result}</h3>
                </div>
                ''', unsafe_allow_html=True)

            st.image(opencv_img, channels="BGR", caption="Processed camera frame", use_container_width=True)

    elif cv_task == "Image Filter & Processing Sandbox":
        st.markdown('<div class="section-title">⚙️ Pixel Transformation Engine</div>', unsafe_allow_html=True)

        img_upload = st.file_uploader("Upload an image asset to transform:", type=["jpg", "png", "jpeg"])

        if img_upload is not None:
            f_bytes = np.asarray(bytearray(img_upload.read()), dtype=np.uint8)
            src_img = cv2.imdecode(f_bytes, 1)

            filter_mode = st.radio("Choose transformation filter:", ["Grayscale Conversion", "Canny Edge Detection", "Otsu Thresholding"])

            if filter_mode == "Grayscale Conversion":
                output = cv2.cvtColor(src_img, cv2.COLOR_BGR2GRAY)
            elif filter_mode == "Canny Edge Detection":
                output = cv2.Canny(src_img, 100, 200)
            else:
                gray = cv2.cvtColor(src_img, cv2.COLOR_BGR2GRAY)
                _, output = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

            st.image(output, caption="Processed output", use_container_width=True)

elif app_mode == "✍️ NLP: Text Processing Pipeline":
    st.markdown('<div class="main-title">NLP Pipeline Simulator</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-title">Transform raw text into processed tokens and frequency-based vector representations.</div>', unsafe_allow_html=True)

    sample_text = st.text_area(
        "Enter text corpus line to process:",
        "Artificial Intelligence is changing the world. Computer Vision and NLP are part of Class 12 AI syllabus!"
    )

    if st.button("Execute Pipeline Step Analysis"):
        st.markdown('<div class="section-title">🛠️ Execution Pipeline Stages</div>', unsafe_allow_html=True)

        lower_text = sample_text.lower()
        punctuations = '''!()-[]{};:'"\\,<>./?@#$%^&*_~'''
        no_punct = "".join(char for char in lower_text if char not in punctuations)
        tokens = no_punct.split()

        st.write("**Step 1: Text Tokenization (Lowercase + punctuation cleaned)**")
        st.json(tokens)

        cbse_stop_words = ["is", "the", "and", "are", "of", "to", "in", "a", "an", "for", "with"]
        filtered_tokens = [w for w in tokens if w not in cbse_stop_words]

        st.write("**Step 2: Stop Word Removal**")
        st.success(f"Tokens remaining: {filtered_tokens}")

        def basic_stemmer(word):
            if word.endswith("ing"):
                return word[:-3]
            if word.endswith("ed"):
                return word[:-2]
            if word.endswith("s") and len(word) > 3:
                return word[:-1]
            return word

        stemmed_tokens = [basic_stemmer(w) for w in filtered_tokens]
        st.write("**Step 3: Stemming / Root Extraction**")
        st.info(f"Stemmed roots: {stemmed_tokens}")

        st.write("**Step 4: Bag of Words Frequency Table**")
        vocab_frequency = {}
        for word in stemmed_tokens:
            vocab_frequency[word] = vocab_frequency.get(word, 0) + 1

        st.table([{"Term (Token)": k, "Frequency Count": v} for k, v in vocab_frequency.items()])
