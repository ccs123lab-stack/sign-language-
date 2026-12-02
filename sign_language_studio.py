import csv
import io
import random
import re

import numpy as np
import streamlit as st


SIGNS = {
    "HELLO": {
        "category": "Everyday",
        "description": "Hold a flat hand near your forehead, then move it outward in a small greeting.",
        "tip": "Keep the movement relaxed, like a small wave away from your brow.",
    },
    "THANK YOU": {
        "category": "Everyday",
        "description": "Touch the fingertips of a flat hand to your chin, then move the hand forward and down.",
        "tip": "Let your facial expression carry the warmth of the phrase.",
    },
    "PLEASE": {
        "category": "Everyday",
        "description": "Place a flat hand on your chest and move it in a small circle.",
        "tip": "Use a natural, gentle circular movement.",
    },
    "YES": {
        "category": "Conversation",
        "description": "Make a fist and nod it up and down, as if it were a small head agreeing.",
        "tip": "Keep the wrist loose and the movement compact.",
    },
    "NO": {
        "category": "Conversation",
        "description": "Extend your index and middle fingers, then bring them down to meet your thumb.",
        "tip": "The two fingers close together once, like a small beak.",
    },
    "HELP": {
        "category": "Conversation",
        "description": "Place a closed fist on your open, upturned palm and lift both hands together.",
        "tip": "Keep the supporting palm open and easy to see.",
    },
    "SORRY": {
        "category": "Feelings",
        "description": "Make a fist and move it in a small circle over the center of your chest.",
        "tip": "A sincere facial expression is part of the message.",
    },
    "LOVE": {
        "category": "Feelings",
        "description": "Cross both arms over your chest, with hands in loose fists.",
        "tip": "Hold the shape comfortably without squeezing your arms.",
    },
}

STUDIO_PAGES = [
    "Overview",
    "Sign library",
    "Practice",
    "Camera lab",
    "Text tools",
    "Learning map",
]


def _initialize_session():
    defaults = {
        "studio_completed_tasks": set(),
        "studio_practice_score": 0,
        "studio_practice_attempts": 0,
        "studio_practice_sign": random.choice(list(SIGNS)),
        "studio_practice_checked": False,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _mark_complete(task):
    st.session_state.studio_completed_tasks.add(task)


def _page_heading(eyebrow, title, intro):
    st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-intro">{intro}</div>', unsafe_allow_html=True)


def render_sign_language_studio(cv2_module=None):
    _initialize_session()

    st.markdown(
        """
        <style>
        .eyebrow { color: #176d52; font: 500 .75rem monospace; text-transform: uppercase; }
        .page-title { color: #17231e; font-size: 2rem; font-weight: 800; margin: .35rem 0; }
        .page-intro { color: #64736a; margin-bottom: 1.2rem; }
        .panel { background: #fff; border: 1px solid #dce4da; border-radius: 8px; padding: 1rem 1.2rem; }
        .sign-word { color: #176d52; font-size: 2rem; font-weight: 800; margin: .3rem 0; }
        .note { border-left: 3px solid #176d52; background: #e8f0e8; padding: .8rem 1rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    page = st.radio("STUDIO WORKSPACE", STUDIO_PAGES, horizontal=True)
    completed = st.session_state.studio_completed_tasks

    if page == "Overview":
        st.markdown(
            '<div class="panel"><div class="eyebrow">Sign-language learning</div>'
            '<h2>Learn to sign. Build understanding.</h2>'
            '<p>Explore everyday ASL signs, practice recall, and experiment with image processing.</p></div>',
            unsafe_allow_html=True,
        )
        columns = st.columns(3)
        columns[0].metric("Signs in your library", len(SIGNS))
        attempts = st.session_state.studio_practice_attempts
        score = st.session_state.studio_practice_score
        columns[1].metric("Practice accuracy", f"{round(100 * score / max(attempts, 1))}%")
        columns[2].metric("Learning tasks", f"{len(completed)} / 5")
        st.info("A camera image processor is not a sign-language translator.")

    elif page == "Sign library":
        _page_heading("SIGN LIBRARY / ASL", "Everyday signs", "Browse a starter set, then practice at a comfortable pace.")
        categories = ["All signs"] + sorted({entry["category"] for entry in SIGNS.values()})
        category = st.selectbox("Filter by topic", categories)
        available = [
            name for name, info in SIGNS.items()
            if category == "All signs" or info["category"] == category
        ]
        sign = st.selectbox("Choose a sign", available)
        info = SIGNS[sign]
        st.markdown(
            f'<div class="panel"><div class="eyebrow">{info["category"]} / ASL</div>'
            f'<div class="sign-word">{sign}</div><p>{info["description"]}</p></div>',
            unsafe_allow_html=True,
        )
        st.subheader("Movement cue")
        st.write(info["tip"])
        if st.button("Mark sign library explored", type="primary"):
            _mark_complete("library")
            st.success("Library task complete.")
        st.info("ASL is a full language with its own grammar, not a word-for-word version of English.")

    elif page == "Practice":
        _page_heading("PRACTICE / RECALL", "Make it stick", "Read a movement cue and choose the matching sign.")
        current_sign = st.session_state.studio_practice_sign
        st.markdown(
            f'<div class="panel"><div class="eyebrow">What sign is this?</div>'
            f'<h3>{SIGNS[current_sign]["description"]}</h3>'
            f'<p>{SIGNS[current_sign]["tip"]}</p></div>',
            unsafe_allow_html=True,
        )
        choices = ["Choose a sign"] + sorted(SIGNS)
        answer = st.selectbox("Your answer", choices, key="studio_practice_answer")
        check_col, next_col, score_col = st.columns([1, 1, 2])
        check_answer = check_col.button(
            "Check answer",
            type="primary",
            disabled=st.session_state.studio_practice_checked,
        )
        next_round = next_col.button("New round")
        score_col.metric(
            "Correct",
            f'{st.session_state.studio_practice_score} / {st.session_state.studio_practice_attempts}',
        )

        if check_answer:
            st.session_state.studio_practice_attempts += 1
            st.session_state.studio_practice_checked = True
            if answer == current_sign:
                st.session_state.studio_practice_score += 1
                _mark_complete("practice")
                st.success("That's right. Nice recall.")
            else:
                st.warning(f"The sign was {current_sign}. Review its movement cue, then try another round.")
        if st.session_state.studio_practice_checked:
            st.caption(f'Answer: {current_sign} · {SIGNS[current_sign]["category"]}')
        if next_round:
            st.session_state.studio_practice_sign = random.choice(
                [name for name in SIGNS if name != current_sign]
            )
            st.session_state.studio_practice_checked = False
            st.session_state.studio_practice_answer = "Choose a sign"
            st.rerun()

    elif page == "Camera lab":
        _page_heading("COMPUTER VISION / LAB", "Image processing bench", "This lab does not identify or translate signs.")
        if cv2_module is None:
            st.error("OpenCV is unavailable. Check the deployment dependencies.")
            return
        source = st.radio("Image source", ["Upload an image", "Use camera"], horizontal=True)
        image_file = (
            st.file_uploader("Choose an image", type=["jpg", "jpeg", "png"])
            if source == "Upload an image"
            else st.camera_input("Capture a hand shape or any other image")
        )
        if image_file is None:
            st.caption("Upload a JPG or PNG, or capture an image to begin.")
            return

        image_bytes = np.frombuffer(image_file.getvalue(), dtype=np.uint8)
        image = cv2_module.imdecode(image_bytes, cv2_module.IMREAD_COLOR)
        if image is None:
            st.error("That image could not be decoded. Try a JPG or PNG file.")
            return

        tool_col, preview_col = st.columns([1, 2])
        with tool_col:
            operation = st.selectbox(
                "Processing operation",
                ["Grayscale", "Edge detection", "Threshold", "Blur"],
            )
            if operation == "Edge detection":
                edge_strength = st.slider("Edge sensitivity", 20, 200, 90, 5)
            elif operation == "Threshold":
                threshold = st.slider("Brightness threshold", 0, 255, 127)
            elif operation == "Blur":
                blur_size = st.slider("Blur strength", 3, 21, 7, 2)

        gray = cv2_module.cvtColor(image, cv2_module.COLOR_BGR2GRAY)
        if operation == "Grayscale":
            result = gray
        elif operation == "Edge detection":
            result = cv2_module.Canny(gray, edge_strength, edge_strength * 2)
        elif operation == "Threshold":
            _, result = cv2_module.threshold(gray, threshold, 255, cv2_module.THRESH_BINARY)
        else:
            result = cv2_module.GaussianBlur(image, (blur_size, blur_size), 0)
            result = cv2_module.cvtColor(result, cv2_module.COLOR_BGR2RGB)

        with preview_col:
            original_col, result_col = st.columns(2)
            original_col.image(
                cv2_module.cvtColor(image, cv2_module.COLOR_BGR2RGB),
                caption="Original",
                width="stretch",
            )
            result_col.image(result, caption=operation, width="stretch")
            st.caption(f"Image dimensions: {image.shape[1]} × {image.shape[0]} pixels")
        if st.button("Mark vision lab explored", type="primary"):
            _mark_complete("vision")
            st.success("Vision lab task complete.")

    elif page == "Text tools":
        _page_heading("LANGUAGE / TEXT TOOLS", "Phrase & fingerspelling", "Preview English letters, not a signed sentence.")
        phrase = st.text_area("Type a short phrase", "Hello, thank you!", max_chars=240)
        cleaned = re.sub(r"[^A-Za-z0-9' ]", "", phrase).upper()
        words = cleaned.split()
        st.code("   |   ".join(" ".join(word) for word in words) if words else "Type a phrase to begin")
        columns = st.columns(2)
        columns[0].metric("Words", len(words))
        columns[1].metric("Characters", len(phrase))
        frequencies = {}
        for word in words:
            frequencies[word] = frequencies.get(word, 0) + 1
        if frequencies:
            st.bar_chart(frequencies)
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow(["word", "frequency"])
            writer.writerows(frequencies.items())
            st.download_button("Download word counts as CSV", output.getvalue(), "phrase-word-counts.csv", "text/csv")
        if st.button("Mark text tools explored", type="primary"):
            _mark_complete("text")
            st.success("Text tools task complete.")

    else:
        _page_heading("LEARNING MAP / DOMAINS", "A broader view of signing", "Connect language learning with access, technology, and the people who shape a living language.")
        domains = [
            ("Language & culture", "ASL vocabulary, grammar, regional variation, and Deaf culture."),
            ("Computer vision", "Pixels, lighting, framing, and image features used in vision systems."),
            ("Language technology", "Text processing and why written English is not a direct translation of ASL."),
            ("Accessibility & ethics", "Consent, representation, privacy, and the limits of automated interpretation."),
        ]
        for domain, description in domains:
            st.markdown(
                f'<div class="panel"><div class="eyebrow">LEARNING DOMAIN</div>'
                f'<h3>{domain}</h3><p>{description}</p></div>',
                unsafe_allow_html=True,
            )
        tasks = [
            ("library", "Explore the ASL sign library"),
            ("practice", "Get a practice question correct"),
            ("vision", "Process an image in the camera lab"),
            ("text", "Explore phrase and fingerspelling tools"),
            ("reflection", "Review technology limits and accessibility"),
        ]
        st.subheader("Starter tasks")
        for task_id, label in tasks:
            col_label, col_button = st.columns([4, 1])
            col_label.write(("✓ " if task_id in completed else "○ ") + label)
            if task_id == "reflection" and task_id not in completed:
                if col_button.button("Complete", key="studio_complete_reflection"):
                    _mark_complete(task_id)
                    st.rerun()

    st.progress(
        min(len(completed) / 5, 1.0),
        text=f"{len(completed)} of 5 Studio tasks complete",
    )
