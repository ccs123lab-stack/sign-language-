
import streamlit as st
import cv2
import numpy as np
import pandas as pd
import re
import random
import urllib.request
from pathlib import Path
from collections import Counter

# Optional NLP library
from nltk.stem import PorterStemmer

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="CBSE Class 12 AI Lab",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 100%);
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

.hero {
    background: linear-gradient(120deg, #1e3a8a, #4338ca, #7c3aed);
    padding: 35px;
    border-radius: 20px;
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 38px;
    font-weight: 800;
    color: white;
}

.hero p {
    font-size: 17px;
    color: #e0e7ff;
}

.section-card {
    background: white;
    padding: 24px;
    border-radius: 16px;
    border: 1px solid #e5e7eb;
    box-shadow: 0 4px 12px rgba(30, 58, 138, 0.05);
    margin-bottom: 18px;
}

.section-card h3 {
    color: #1e3a8a;
}

.metric-card {
    background: white;
    padding: 20px;
    border-radius: 14px;
    text-align: center;
    border: 1px solid #e5e7eb;
}

.metric-value {
    font-size: 28px;
    font-weight: 800;
    color: #4338ca;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    border: none;
    background: linear-gradient(90deg, #4338ca, #7c3aed);
    color: white;
}

div.stButton > button:hover {
    color: white;
    border: 1px solid #4338ca;
}

[data-testid="stSidebar"] {
    background: #111827;
}

[data-testid="stSidebar"] * {
    color: #f9fafb;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #e5e7eb;
}
</style>
""", unsafe_allow_html=True)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def section_header(title, subtitle):
    st.markdown(f"""
    <div class="hero">
        <h1>{title}</h1>
        <p>{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)


def decode_image(uploaded_file):
    """Convert an uploaded image into an OpenCV BGR array."""
    if uploaded_file is None:
        return None

    file_bytes = np.asarray(
        bytearray(uploaded_file.getvalue()),
        dtype=np.uint8
    )

    image = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)

    return image


def display_cv_image(image, caption="Processed Image"):
    """Display OpenCV images correctly in Streamlit."""
    if image is None:
        return

    if len(image.shape) == 2:
        st.image(
            image,
            caption=caption,
            use_container_width=True
        )
    else:
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        st.image(
            rgb,
            caption=caption,
            use_container_width=True
        )


def resize_image(image, width=800):
    """Resize image while preserving aspect ratio."""
    height, original_width = image.shape[:2]

    if original_width <= width:
        return image

    ratio = width / original_width

    return cv2.resize(
        image,
        (width, int(height * ratio))
    )


def get_gesture_model():
    """
    Download the official MediaPipe gesture recognition model
    on first use.
    """
    model_dir = Path("models")
    model_dir.mkdir(exist_ok=True)

    model_path = model_dir / "gesture_recognizer.task"

    if not model_path.exists():
        model_url = (
            "https://storage.googleapis.com/"
            "mediapipe-models/gesture_recognizer/"
            "gesture_recognizer/float16/1/"
            "gesture_recognizer.task"
        )

        try:
            with st.spinner("Downloading gesture recognition model..."):
                urllib.request.urlretrieve(
                    model_url,
                    model_path
                )

        except Exception as error:
            st.error(f"Model download failed: {error}")
            return None

    return str(model_path)


def recognize_gesture(image):
    """Recognize hand gestures using MediaPipe Tasks."""
    try:
        import mediapipe as mp

        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision

        model_path = get_gesture_model()

        if model_path is None:
            return None, None

        options = vision.GestureRecognizerOptions(
            base_options=python.BaseOptions(
                model_asset_path=model_path
            ),
            running_mode=vision.RunningMode.IMAGE,
            num_hands=1,
            min_hand_detection_confidence=0.5
        )

        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        with vision.GestureRecognizer.create_from_options(
            options
        ) as recognizer:

            result = recognizer.recognize(mp_image)

        if not result.gestures:
            return None, None

        category = result.gestures[0][0]

        return category.category_name, category.score

    except Exception as error:
        st.error(f"Gesture recognition error: {error}")
        return None, None


def determine_rps_result(player, computer):
    """Determine Rock-Paper-Scissors outcome."""
    if player == computer:
        return "Draw"

    winning_moves = {
        "Rock": "Scissors",
        "Paper": "Rock",
        "Scissors": "Paper"
    }

    if winning_moves[player] == computer:
        return "You win!"

    return "AI wins!"


# ============================================================
# SESSION STATE
# ============================================================

if "player_score" not in st.session_state:
    st.session_state.player_score = 0

if "computer_score" not in st.session_state:
    st.session_state.computer_score = 0

if "draw_score" not in st.session_state:
    st.session_state.draw_score = 0

if "game_history" not in st.session_state:
    st.session_state.game_history = []


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.markdown("## 🤖 AI LAB")

    st.markdown("### CBSE Class 12")
    st.caption("Artificial Intelligence | Code 417")

    st.markdown("---")

    app_mode = st.radio(
        "NAVIGATION",
        [
            "🏠 Dashboard",
            "📷 Computer Vision",
            "🔤 Natural Language Processing",
            "📚 AI Concepts & Quiz"
        ]
    )

    st.markdown("---")

    st.caption("Learning AI through practical exploration")


# ============================================================
# MODULE 1: DASHBOARD
# ============================================================

if app_mode == "🏠 Dashboard":

    section_header(
        "CBSE Class 12 AI Exploration Lab",
        "Learn Artificial Intelligence through interactive experiments."
    )

    st.markdown("## Welcome to the AI Lab")

    st.write(
        "This application demonstrates important concepts from "
        "the CBSE Artificial Intelligence curriculum using "
        "interactive computer vision and NLP experiments."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("""
        <div class="section-card">
            <h3>👁️ Computer Vision</h3>
            <p>Explore how machines understand images and visual data.</p>
            <ul>
                <li>Image acquisition</li>
                <li>Color spaces</li>
                <li>Thresholding</li>
                <li>Edge detection</li>
                <li>Gesture recognition</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown("""
        <div class="section-card">
            <h3>🔤 Natural Language Processing</h3>
            <p>Understand how machines process human language.</p>
            <ul>
                <li>Tokenization</li>
                <li>Stop-word removal</li>
                <li>Stemming</li>
                <li>Lemmatization</li>
                <li>Bag of Words</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown("""
        <div class="section-card">
            <h3>🧠 AI Concepts</h3>
            <p>Explore important AI fundamentals.</p>
            <ul>
                <li>Machine learning</li>
                <li>Classification</li>
                <li>Training data</li>
                <li>Model evaluation</li>
                <li>Ethical AI</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("## Learning Dashboard")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("AI Domains", "2", "CV + NLP")

    with c2:
        st.metric("CV Experiments", "8", "Image processing")

    with c3:
        st.metric("NLP Stages", "5", "Text pipeline")

    st.info(
        "Select a module from the sidebar to begin your "
        "interactive AI exploration."
    )


# ============================================================
# MODULE 2: COMPUTER VISION
# ============================================================

elif app_mode == "📷 Computer Vision":

    section_header(
        "Computer Vision Laboratory",
        "Explore image processing, feature extraction, and gesture recognition."
    )

    cv_task = st.selectbox(
        "Choose an experiment:",
        [
            "✊ Rock-Paper-Scissors Gesture Recognition",
            "🖼️ Image Processing Sandbox",
            "🔍 Contour & Shape Analysis",
            "📊 Pixel Analysis Laboratory"
        ]
    )

    # --------------------------------------------------------
    # CV TASK 1: GESTURE RECOGNITION
    # --------------------------------------------------------

    if cv_task == "✊ Rock-Paper-Scissors Gesture Recognition":

        st.markdown("## ✊ Hand Gesture Recognition")

        st.write(
            "Capture an image of your hand. The pretrained "
            "MediaPipe model will recognize the gesture."
        )

        st.markdown("""
        | Gesture | Game Move |
        |---|---|
        | Closed Fist | Rock |
        | Open Palm | Paper |
        | Victory Sign | Scissors |
        """)

        st.info(
            "For best results, keep your hand visible, "
            "use a plain background, and ensure adequate lighting."
        )

        camera_image = st.camera_input(
            "Capture your hand gesture"
        )

        if camera_image is not None:

            image = decode_image(camera_image)

            if image is not None:

                display_cv_image(
                    image,
                    "Captured Camera Image"
                )

                if st.button("🔍 Analyze Hand Gesture"):

                    gesture, confidence = recognize_gesture(image)

                    gesture_mapping = {
                        "Closed_Fist": "Rock",
                        "Open_Palm": "Paper",
                        "Victory": "Scissors"
                    }

                    if gesture in gesture_mapping:

                        player_move = gesture_mapping[gesture]

                        computer_move = random.choice(
                            ["Rock", "Paper", "Scissors"]
                        )

                        result = determine_rps_result(
                            player_move,
                            computer_move
                        )

                        if result == "You win!":
                            st.session_state.player_score += 1

                        elif result == "AI wins!":
                            st.session_state.computer_score += 1

                        else:
                            st.session_state.draw_score += 1

                        st.session_state.game_history.append({
                            "Player": player_move,
                            "AI": computer_move,
                            "Result": result,
                            "Confidence": round(confidence, 3)
                        })

                        st.markdown("## 🎮 Round Result")

                        c1, c2, c3 = st.columns(3)

                        with c1:
                            st.metric(
                                "Your Move",
                                player_move
                            )

                        with c2:
                            st.metric(
                                "AI Move",
                                computer_move
                            )

                        with c3:
                            st.metric(
                                "Outcome",
                                result
                            )

                        st.progress(
                            min(max(confidence, 0.0), 1.0),
                            text=(
                                f"Gesture Confidence: "
                                f"{confidence:.1%}"
                            )
                        )

                        if result == "You win!":
                            st.success("🎉 Congratulations!")

                        elif result == "AI wins!":
                            st.warning("🤖 AI wins this round!")

                        else:
                            st.info("🤝 It's a draw!")

                    elif gesture == "None":
                        st.warning(
                            "No recognizable hand gesture found."
                        )

                    else:
                        st.warning(
                            f"Recognized gesture: {gesture}. "
                            "Use Rock, Paper, or Scissors."
                        )

        st.markdown("## 🏆 Scoreboard")

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Player Wins",
            st.session_state.player_score
        )

        c2.metric(
            "AI Wins",
            st.session_state.computer_score
        )

        c3.metric(
            "Draws",
            st.session_state.draw_score
        )

        if st.button("🔄 Reset Game"):

            st.session_state.player_score = 0
            st.session_state.computer_score = 0
            st.session_state.draw_score = 0
            st.session_state.game_history = []

            st.rerun()

        if st.session_state.game_history:

            st.markdown("### Game History")

            st.dataframe(
                pd.DataFrame(
                    st.session_state.game_history
                ),
                use_container_width=True
            )

    # --------------------------------------------------------
    # CV TASK 2: IMAGE PROCESSING
    # --------------------------------------------------------

    elif cv_task == "🖼️ Image Processing Sandbox":

        st.markdown("## 🖼️ Image Processing Engine")

        uploaded_file = st.file_uploader(
            "Upload an image",
            type=["jpg", "jpeg", "png", "bmp"]
        )

        if uploaded_file is not None:

            image = decode_image(uploaded_file)

            if image is not None:

                image = resize_image(image)

                filter_mode = st.selectbox(
                    "Select image processing operation",
                    [
                        "Original Image",
                        "Grayscale Conversion",
                        "Gaussian Blur",
                        "Median Blur",
                        "Binary Threshold",
                        "Adaptive Threshold",
                        "Otsu Threshold",
                        "Canny Edge Detection",
                        "Sobel Edge Detection",
                        "Laplacian Edge Detection",
                        "Histogram Equalization",
                        "Color Channel Extraction",
                        "Image Negative",
                        "Sharpening",
                        "Morphological Dilation",
                        "Morphological Erosion"
                    ]
                )

                col1, col2 = st.columns(2)

                with col1:
                    display_cv_image(
                        image,
                        "Original Image"
                    )

                # Convert to grayscale when needed
                gray = cv2.cvtColor(
                    image,
                    cv2.COLOR_BGR2GRAY
                )

                with col2:

                    if filter_mode == "Original Image":
                        output = image

                    elif filter_mode == "Grayscale Conversion":
                        output = gray

                    elif filter_mode == "Gaussian Blur":

                        kernel = st.slider(
                            "Gaussian Kernel Size",
                            3, 21, 7, step=2
                        )

                        output = cv2.GaussianBlur(
                            image,
                            (kernel, kernel),
                            0
                        )

                    elif filter_mode == "Median Blur":

                        kernel = st.slider(
                            "Median Kernel Size",
                            3, 21, 5, step=2
                        )

                        output = cv2.medianBlur(
                            image,
                            kernel
                        )

                    elif filter_mode == "Binary Threshold":

                        threshold_value = st.slider(
                            "Threshold Value",
                            0, 255, 127
                        )

                        _, output = cv2.threshold(
                            gray,
                            threshold_value,
                            255,
                            cv2.THRESH_BINARY
                        )

                    elif filter_mode == "Adaptive Threshold":

                        output = cv2.adaptiveThreshold(
                            gray,
                            255,
                            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                            cv2.THRESH_BINARY,
                            11,
                            2
                        )

                    elif filter_mode == "Otsu Threshold":

                        _, output = cv2.threshold(
                            gray,
                            0,
                            255,
                            cv2.THRESH_BINARY + cv2.THRESH_OTSU
                        )

                    elif filter_mode == "Canny Edge Detection":

                        low = st.slider(
                            "Lower Threshold",
                            0, 255, 100
                        )

                        high = st.slider(
                            "Upper Threshold",
                            0, 255, 200
                        )

                        output = cv2.Canny(
                            gray,
                            low,
                            high
                        )

                    elif filter_mode == "Sobel Edge Detection":

                        sobel_x = cv2.Sobel(
                            gray,
                            cv2.CV_64F,
                            1, 0,
                            ksize=3
                        )

                        sobel_y = cv2.Sobel(
                            gray,
                            cv2.CV_64F,
                            0, 1,
                            ksize=3
                        )

                        magnitude = cv2.magnitude(
                            sobel_x,
                            sobel_y
                        )

                        output = cv2.convertScaleAbs(
                            magnitude
                        )

                    elif filter_mode == "Laplacian Edge Detection":

                        laplacian = cv2.Laplacian(
                            gray,
                            cv2.CV_64F
                        )

                        output = cv2.convertScaleAbs(
                            laplacian
                        )

                    elif filter_mode == "Histogram Equalization":

                        output = cv2.equalizeHist(
                            gray
                        )

                    elif filter_mode == "Color Channel Extraction":

                        channel = st.selectbox(
                            "Select channel",
                            ["Blue", "Green", "Red"]
                        )

                        channel_map = {
                            "Blue": 0,
                            "Green": 1,
                            "Red": 2
                        }

                        output = image[:, :, channel_map[channel]]

                    elif filter_mode == "Image Negative":

                        output = 255 - image

                    elif filter_mode == "Sharpening":

                        kernel = np.array([
                            [0, -1, 0],
                            [-1, 5, -1],
                            [0, -1, 0]
                        ])

                        output = cv2.filter2D(
                            image,
                            -1,
                            kernel
                        )

                    elif filter_mode == "Morphological Dilation":

                        kernel = np.ones(
                            (5, 5),
                            np.uint8
                        )

                        output = cv2.dilate(
                            gray,
                            kernel,
                            iterations=1
                        )

                    elif filter_mode == "Morphological Erosion":

                        kernel = np.ones(
                            (5, 5),
                            np.uint8
                        )

                        output = cv2.erode(
                            gray,
                            kernel,
                            iterations=1
                        )

                    display_cv_image(
                        output,
                        filter_mode
                    )

                st.markdown("### 📐 Image Information")

                height, width = image.shape[:2]

                c1, c2, c3 = st.columns(3)

                c1.metric("Width", f"{width}px")
                c2.metric("Height", f"{height}px")
                c3.metric("Channels", image.shape[2])

                # Download processed image
                success, encoded = cv2.imencode(
                    ".png",
                    output
                )

                if success:

                    st.download_button(
                        "⬇️ Download Processed Image",
                        data=encoded.tobytes(),
                        file_name="processed_image.png",
                        mime="image/png"
                    )

    # --------------------------------------------------------
    # CV TASK 3: CONTOUR ANALYSIS
    # --------------------------------------------------------

    elif cv_task == "🔍 Contour & Shape Analysis":

        st.markdown("## 🔍 Contour Detection Laboratory")

        uploaded_file = st.file_uploader(
            "Upload a shape image",
            type=["jpg", "jpeg", "png"]
        )

        if uploaded_file is not None:

            image = decode_image(uploaded_file)

            gray = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2GRAY
            )

            threshold = st.slider(
                "Binary Threshold",
                0, 255, 127
            )

            _, binary = cv2.threshold(
                gray,
                threshold,
                255,
                cv2.THRESH_BINARY
            )

            contours, hierarchy = cv2.findContours(
                binary,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )

            output = image.copy()

            cv2.drawContours(
                output,
                contours,
                -1,
                (0, 255, 0),
                3
            )

            display_cv_image(
                output,
                "Detected Contours"
            )

            st.metric(
                "Number of Detected Shapes",
                len(contours)
            )

            contour_data = []

            for index, contour in enumerate(contours):

                area = cv2.contourArea(contour)
                perimeter = cv2.arcLength(
                    contour,
                    True
                )

                contour_data.append({
                    "Contour": index + 1,
                    "Area": round(area, 2),
                    "Perimeter": round(perimeter, 2)
                })

            if contour_data:

                st.dataframe(
                    pd.DataFrame(contour_data),
                    use_container_width=True
                )

    # --------------------------------------------------------
    # CV TASK 4: PIXEL ANALYSIS
    # --------------------------------------------------------

    elif cv_task == "📊 Pixel Analysis Laboratory":

        st.markdown("## 📊 Pixel Analysis")

        uploaded_file = st.file_uploader(
            "Upload an image",
            type=["jpg", "jpeg", "png"]
        )

        if uploaded_file is not None:

            image = decode_image(uploaded_file)

            gray = cv2.cvtColor(
                image,
                cv2.COLOR_BGR2GRAY
            )

            display_cv_image(
                gray,
                "Grayscale Image"
            )

            pixel_values = gray.flatten()

            st.write("### Statistical Analysis")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Minimum",
                int(pixel_values.min())
            )

            c2.metric(
                "Maximum",
                int(pixel_values.max())
            )

            c3.metric(
                "Mean",
                round(float(pixel_values.mean()), 2)
            )

            c4.metric(
                "Standard Deviation",
                round(float(pixel_values.std()), 2)
            )

            histogram = cv2.calcHist(
                [gray],
                [0],
                None,
                [256],
                [0, 256]
            )

            histogram_df = pd.DataFrame({
                "Pixel Intensity": range(256),
                "Frequency": histogram.flatten()
            })

            st.line_chart(
                histogram_df.set_index(
                    "Pixel Intensity"
                )
            )


# ============================================================
# MODULE 3: NLP
# ============================================================

elif app_mode == "🔤 Natural Language Processing":

    section_header(
        "Natural Language Processing Laboratory",
        "Transform human language into structured numerical representations."
    )

    st.markdown("## 📝 Text Processing Pipeline")

    sample_text = st.text_area(
        "Enter your text corpus:",
        "Artificial Intelligence is changing the world. "
        "Computer Vision and NLP are important parts of AI."
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("### Processing Options")

        remove_stopwords = st.checkbox(
            "Remove stop words",
            value=True
        )

        perform_stemming = st.checkbox(
            "Apply stemming",
            value=True
        )

        perform_lemmatization = st.checkbox(
            "Apply simple lemmatization",
            value=False
        )

    with col2:

        st.markdown("### Pipeline Information")

        st.info(
            "The pipeline performs normalization, tokenization, "
            "stop-word filtering, stemming, and vectorization."
        )

    if st.button("🚀 Execute NLP Pipeline"):

        # ----------------------------------------------------
        # STEP 1: NORMALIZATION
        # ----------------------------------------------------

        normalized_text = sample_text.lower()

        st.markdown("### Step 1: Text Normalization")

        st.code(normalized_text)

        # ----------------------------------------------------
        # STEP 2: TOKENIZATION
        # ----------------------------------------------------

        tokens = re.findall(
            r"\b[a-zA-Z]+\b",
            normalized_text
        )

        st.markdown("### Step 2: Tokenization")

        st.write(tokens)

        st.metric(
            "Total Tokens",
            len(tokens)
        )

        # ----------------------------------------------------
        # STEP 3: STOP WORD REMOVAL
        # ----------------------------------------------------

        stop_words = {
            "is", "the", "and", "are", "of",
            "to", "in", "a", "an", "for",
            "with", "on", "at", "by", "it",
            "this", "that", "from", "as",
            "was", "were", "be", "or"
        }

        if remove_stopwords:

            filtered_tokens = [
                word
                for word in tokens
                if word not in stop_words
            ]

        else:

            filtered_tokens = tokens

        st.markdown("### Step 3: Stop Word Removal")

        st.write(filtered_tokens)

        st.metric(
            "Remaining Tokens",
            len(filtered_tokens)
        )

        # ----------------------------------------------------
        # STEP 4: STEMMING
        # ----------------------------------------------------

        stemmer = PorterStemmer()

        if perform_stemming:

            stemmed_tokens = [
                stemmer.stem(word)
                for word in filtered_tokens
            ]

        else:

            stemmed_tokens = filtered_tokens

        st.markdown("### Step 4: Stemming")

        st.write(stemmed_tokens)

        # ----------------------------------------------------
        # STEP 5: SIMPLE LEMMATIZATION
        # ----------------------------------------------------

        if perform_lemmatization:

            simple_lemma_rules = {
                "children": "child",
                "mice": "mouse",
                "feet": "foot",
                "better": "good",
                "worse": "bad"
            }

            lemmatized_tokens = []

            for word in stemmed_tokens:

                lemmatized_tokens.append(
                    simple_lemma_rules.get(
                        word,
                        word
                    )
                )

            st.markdown("### Step 5: Simple Lemmatization")

            st.write(lemmatized_tokens)

            final_tokens = lemmatized_tokens

        else:

            final_tokens = stemmed_tokens

        # ----------------------------------------------------
        # STEP 6: BAG OF WORDS
        # ----------------------------------------------------

        st.markdown("### Step 6: Bag of Words")

        vocabulary = sorted(
            set(final_tokens)
        )

        frequencies = Counter(
            final_tokens
        )

        bow_df = pd.DataFrame({
            "Word": vocabulary,
            "Frequency": [
                frequencies[word]
                for word in vocabulary
            ]
        })

        st.dataframe(
            bow_df,
            use_container_width=True
        )

        # ----------------------------------------------------
        # STEP 7: VECTOR REPRESENTATION
        # ----------------------------------------------------

        st.markdown("### Step 7: Numerical Vector")

        bow_vector = [
            frequencies[word]
            for word in vocabulary
        ]

        st.write("Vocabulary:")

        st.code(str(vocabulary))

        st.write("Bag of Words Vector:")

        st.code(str(bow_vector))

        if vocabulary:

            st.bar_chart(
                bow_df.set_index("Word")
            )

        st.success(
            "NLP pipeline executed successfully!"
        )


# ============================================================
# MODULE 4: AI CONCEPTS AND QUIZ
# ============================================================

elif app_mode == "📚 AI Concepts & Quiz":

    section_header(
        "AI Concepts Explorer",
        "Understand foundational AI concepts and test your knowledge."
    )

    topic = st.selectbox(
        "Choose a topic:",
        [
            "Artificial Intelligence",
            "Machine Learning",
            "Computer Vision",
            "Natural Language Processing",
            "Classification",
            "Training and Testing Data",
            "AI Ethics"
        ]
    )

    concepts = {

        "Artificial Intelligence": (
            "Artificial Intelligence is the ability of machines "
            "to perform tasks that typically require human intelligence."
        ),

        "Machine Learning": (
            "Machine Learning is a subset of AI where computers "
            "learn patterns from data instead of being explicitly "
            "programmed for every situation."
        ),

        "Computer Vision": (
            "Computer Vision enables computers to interpret "
            "and analyze images and videos."
        ),

        "Natural Language Processing": (
            "NLP enables computers to process, analyze, and "
            "understand human language."
        ),

        "Classification": (
            "Classification is a supervised machine learning "
            "task in which an input is assigned to a predefined "
            "category or class."
        ),

        "Training and Testing Data": (
            "Training data is used to teach a model. Testing "
            "data evaluates how well the trained model performs "
            "on previously unseen examples."
        ),

        "AI Ethics": (
            "AI ethics focuses on fairness, privacy, transparency, "
            "accountability, and responsible AI development."
        )
    }

    st.markdown("## 📖 Concept Explanation")

    st.markdown(
        f"""
        <div class="section-card">
            <h3>{topic}</h3>
            <p>{concepts[topic]}</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.markdown("## 🧠 Knowledge Quiz")

    questions = [
        {
            "question": "Which field allows computers to understand images?",
            "options": [
                "NLP",
                "Computer Vision",
                "Spreadsheet Analysis",
                "Database Management"
            ],
            "answer": "Computer Vision"
        },
        {
            "question": "What is the purpose of tokenization?",
            "options": [
                "Convert text into smaller units",
                "Increase image brightness",
                "Train a camera",
                "Remove all numbers"
            ],
            "answer": "Convert text into smaller units"
        },
        {
            "question": "Which technique detects edges in images?",
            "options": [
                "Bag of Words",
                "Stop Word Removal",
                "Canny Edge Detection",
                "Stemming"
            ],
            "answer": "Canny Edge Detection"
        },
        {
            "question": "What is a classification model?",
            "options": [
                "A model that groups inputs into classes",
                "A model that only edits images",
                "A text formatting tool",
                "A file compression algorithm"
            ],
            "answer": "A model that groups inputs into classes"
        }
    ]

    for index, question in enumerate(questions):

        st.markdown(
            f"**Q{index + 1}. {question['question']}**"
        )

        selected = st.radio(
            "Select your answer:",
            question["options"],
            key=f"quiz_{index}"
        )

        if st.button(
            "Check Answer",
            key=f"check_{index}"
        ):

            if selected == question["answer"]:

                st.success("Correct! 🎉")

            else:

                st.error(
                    f"Incorrect. Correct answer: "
                    f"{question['answer']}"
                )


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")

st.markdown(
    """
    <div style="text-align:center; color:#6b7280;">
        <p><strong>CBSE Class 12 Artificial Intelligence Lab</strong></p>
        <p>Educational Project | Computer Vision + NLP</p>
        <p>Built with Python, Streamlit, OpenCV, and MediaPipe</p>
    </div>
    """,
    unsafe_allow_html=True
)
