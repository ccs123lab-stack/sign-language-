import csv
import io
import random
import re

import cv2
import numpy as np
import streamlit as st


st.set_page_config(
    page_title="Sign Language Studio",
    page_icon="🤟",
    layout="wide",
    initial_sidebar_state="expanded",
)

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

NAV_ITEMS = [
    "Overview",
    "Sign library",
    "Practice",
    "Camera lab",
    "Text tools",
    "Learning map",
]

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Manrope:wght@400;500;600;700;800&display=swap');
    :root {
        --ink: #17231e;
        --muted: #64736a;
        --paper: #f5f7f2;
        --green: #176d52;
        --lime: #d3ef74;
        --line: #dce4da;
    }
    html, body, [class*="css"] { font-family: 'Manrope', sans-serif; }
    .stApp { background: var(--paper); color: var(--ink); }
    [data-testid="stSidebar"] { background: #e9eee6; border-right: 1px solid var(--line); }
    [data-testid="stSidebar"] > div:first-child { padding-top: 1.8rem; }
    .brand { font-size: 1.08rem; font-weight: 800; letter-spacing: 0; color: var(--ink); }
    .brand-mark { display: inline-block; margin-right: .4rem; color: var(--green); }
    .eyebrow { color: var(--green); font: 500 .75rem 'DM Mono', monospace; text-transform: uppercase; letter-spacing: 0; }
    .page-title { color: var(--ink); font-size: 2.45rem; line-height: 1.13; font-weight: 800; margin: .35rem 0 .45rem; }
    .page-intro { color: var(--muted); font-size: 1rem; margin-bottom: 1.6rem; }
    .hero { background: #183b30; color: #f4f8ed; border-radius: 8px; padding: 2rem 2.2rem; margin: .4rem 0 1.5rem; }
    .hero h1 { font-size: 2.35rem; line-height: 1.13; margin: .35rem 0 .65rem; color: #f4f8ed; }
    .hero p { color: #d4dfd5; max-width: 690px; margin-bottom: 0; }
    .hero .eyebrow { color: var(--lime); }
    .panel { background: #fff; border: 1px solid var(--line); border-radius: 8px; padding: 1.2rem 1.35rem; min-height: 130px; }
    .panel h3 { font-size: 1.05rem; color: var(--ink); margin: .25rem 0 .5rem; }
    .panel p { color: var(--muted); font-size: .92rem; margin: 0; }
    .sign-word { font-size: 2.1rem; line-height: 1.2; font-weight: 800; color: var(--green); margin: .25rem 0 .65rem; }
    .stat-value { font-size: 1.8rem; font-weight: 800; color: var(--ink); }
    .stat-label { color: var(--muted); font-size: .83rem; }
    .note { border-left: 3px solid var(--green); background: #e8f0e8; padding: .8rem 1rem; color: #33463b; border-radius: 0 6px 6px 0; }
    div[data-testid="stMetric"] { background: #fff; border: 1px solid var(--line); padding: .8rem 1rem; border-radius: 8px; }
    .stButton > button { border-radius: 6px; font-weight: 700; }
    .stButton > button[kind="primary"] { background: var(--green); border-color: var(--green); }
    hr { border-color: var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)

if "completed_tasks" not in st.session_state:
    st.session_state.completed_tasks = set()
if "practice_score" not in st.session_state:
    st.session_state.practice_score = 0
if "practice_attempts" not in st.session_state:
    st.session_state.practice_attempts = 0
if "practice_sign" not in st.session_state:
    st.session_state.practice_sign = random.choice(list(SIGNS))
if "practice_checked" not in st.session_state:
    st.session_state.practice_checked = False


def mark_complete(task):
    st.session_state.completed_tasks.add(task)


def page_heading(eyebrow, title, intro):
    st.markdown(f'<div class="eyebrow">{eyebrow}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-intro">{intro}</div>', unsafe_allow_html=True)


with st.sidebar:
    st.markdown('<div class="brand"><span class="brand-mark">✳</span>Sign Language Studio</div>', unsafe_allow_html=True)
    st.caption("A practical learning space")
    st.divider()
    page = st.radio("WORKSPACE", NAV_ITEMS, label_visibility="visible")
    st.divider()
    st.caption("LEARNING TRACK")
    st.markdown("**American Sign Language · ASL**")
    st.caption("Sign languages vary by region and community. This starter library focuses on ASL.")
    st.progress(len(st.session_state.completed_tasks) / 5, text=f"{len(st.session_state.completed_tasks)} of 5 tasks complete")


if page == "Overview":
    st.markdown(
        '<div class="hero"><div class="eyebrow">Your sign-language workspace</div>'
        '<h1>Learn to sign.<br>Build understanding.</h1>'
        '<p>Explore everyday ASL signs, practice recall, and experiment with the computer-vision ideas behind gesture tools.</p></div>',
        unsafe_allow_html=True,
    )
    metric_a, metric_b, metric_c = st.columns(3)
    metric_a.metric("Signs in your library", len(SIGNS))
    metric_b.metric("Practice accuracy", f"{round(100 * st.session_state.practice_score / max(st.session_state.practice_attempts, 1))}%")
    metric_c.metric("Learning tasks", f"{len(st.session_state.completed_tasks)} / 5")

    st.subheader("Choose a starting point")
    cols = st.columns(3)
    cards = [
        ("01 / Learn", "Sign library", "Browse useful everyday signs with step-by-step movement cues."),
        ("02 / Practice", "Recall studio", "Use short recognition rounds to strengthen what you remember."),
        ("03 / Explore", "Camera lab", "See how grayscale, thresholds, and edges transform an image."),
    ]
    for column, (eyebrow, title, description) in zip(cols, cards):
        with column:
            st.markdown(f'<div class="panel"><div class="eyebrow">{eyebrow}</div><h3>{title}</h3><p>{description}</p></div>', unsafe_allow_html=True)
    st.write("")
    st.markdown('<div class="note">A camera image processor is not a sign-language translator. Automatic sign recognition requires a trained model and broader language context.</div>', unsafe_allow_html=True)


elif page == "Sign library":
    page_heading("SIGN LIBRARY / ASL", "Everyday signs", "Browse a small starter set, then practice the movement at a comfortable pace.")
    categories = ["All signs"] + sorted({entry["category"] for entry in SIGNS.values()})
    category = st.selectbox("Filter by topic", categories)
    available = [name for name, info in SIGNS.items() if category == "All signs" or info["category"] == category]
    selected_sign = st.selectbox("Choose a sign", available)
    info = SIGNS[selected_sign]
    left, right = st.columns([1, 1.35])
    with left:
        st.markdown(f'<div class="panel"><div class="eyebrow">{info["category"]} / ASL</div><div class="sign-word">{selected_sign}</div><p>{info["description"]}</p></div>', unsafe_allow_html=True)
    with right:
        st.subheader("Movement cue")
        st.write(info["tip"])
        st.caption("Practice in front of a mirror if that is comfortable. Handshape, movement, location, and facial expression can all matter.")
        if st.button("Mark sign library explored", type="primary"):
            mark_complete("library")
            st.success("Library task complete.")
    st.info("ASL is a full language with its own grammar, not a word-for-word version of English. These short descriptions are introductory memory cues, not a substitute for learning with Deaf ASL users or qualified instructors.")


elif page == "Practice":
    page_heading("PRACTICE / RECALL", "Make it stick", "Read a movement cue and choose the matching sign. You can start a fresh round at any time.")
    current_sign = st.session_state.practice_sign
    st.markdown(f'<div class="panel"><div class="eyebrow">What sign is this?</div><h3>{SIGNS[current_sign]["description"]}</h3><p>{SIGNS[current_sign]["tip"]}</p></div>', unsafe_allow_html=True)
    choices = ["Choose a sign"] + sorted(SIGNS)
    answer = st.selectbox("Your answer", choices, key="practice_answer")
    check_col, next_col, score_col = st.columns([1, 1, 2])
    with check_col:
        check_answer = st.button("Check answer", type="primary", disabled=st.session_state.practice_checked)
    with next_col:
        next_round = st.button("New round")
    with score_col:
        st.metric("Correct", f'{st.session_state.practice_score} / {st.session_state.practice_attempts}')

    if check_answer:
        st.session_state.practice_attempts += 1
        st.session_state.practice_checked = True
        if answer == current_sign:
            st.session_state.practice_score += 1
            mark_complete("practice")
            st.success("That's right. Nice recall.")
        else:
            st.warning(f"The sign was {current_sign}. Review its movement cue, then try another round.")
    if st.session_state.practice_checked:
        st.caption(f'Answer: {current_sign} · {SIGNS[current_sign]["category"]}')
    if next_round:
        st.session_state.practice_sign = random.choice([name for name in SIGNS if name != current_sign])
        st.session_state.practice_checked = False
        st.session_state.practice_answer = "Choose a sign"
        st.rerun()


elif page == "Camera lab":
    page_heading("COMPUTER VISION / LAB", "Image processing bench", "Try classic vision operations on a photo. This lab does not identify or translate signs.")
    source = st.radio("Image source", ["Upload an image", "Use camera"], horizontal=True)
    image_file = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png"]) if source == "Upload an image" else st.camera_input("Capture a hand shape or any other image")
    if image_file is not None:
        image_bytes = np.frombuffer(image_file.getvalue(), dtype=np.uint8)
        image = cv2.imdecode(image_bytes, cv2.IMREAD_COLOR)
        if image is None:
            st.error("That image could not be decoded. Try a JPG or PNG file.")
        else:
            tool_col, preview_col = st.columns([1, 2])
            with tool_col:
                operation = st.selectbox("Processing operation", ["Grayscale", "Edge detection", "Threshold", "Blur"])
                if operation == "Edge detection":
                    edge_strength = st.slider("Edge sensitivity", 20, 200, 90, 5)
                elif operation == "Threshold":
                    threshold = st.slider("Brightness threshold", 0, 255, 127)
                elif operation == "Blur":
                    blur_size = st.slider("Blur strength", 3, 21, 7, 2)
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            if operation == "Grayscale":
                result = gray
            elif operation == "Edge detection":
                result = cv2.Canny(gray, edge_strength, edge_strength * 2)
            elif operation == "Threshold":
                _, result = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
            else:
                result = cv2.GaussianBlur(image, (blur_size, blur_size), 0)
                result = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
            with preview_col:
                original_col, result_col = st.columns(2)
                original_col.image(cv2.cvtColor(image, cv2.COLOR_BGR2RGB), caption="Original", width="stretch")
                result_col.image(result, caption=operation, width="stretch")
                st.caption(f"Image dimensions: {image.shape[1]} × {image.shape[0]} pixels")
            if st.button("Mark vision lab explored", type="primary"):
                mark_complete("vision")
                st.success("Vision lab task complete.")
    else:
        st.markdown('<div class="panel"><div class="eyebrow">No image loaded</div><h3>Bring an image to the bench</h3><p>Use a JPG or PNG, or capture one with your camera, to compare classic image-processing operations.</p></div>', unsafe_allow_html=True)


elif page == "Text tools":
    page_heading("LANGUAGE / TEXT TOOLS", "Phrase & fingerspelling", "Explore a phrase as text and see its letter-by-letter fingerspelling sequence.")
    phrase = st.text_area("Type a short phrase", "Hello, thank you!", max_chars=240)
    cleaned = re.sub(r"[^A-Za-z0-9' ]", "", phrase).upper()
    words = cleaned.split()
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown('<div class="panel"><div class="eyebrow">Fingerspelling text preview</div><h3>Letters, not a signed sentence</h3><p>This is a text representation of the English letters. Natural ASL translation needs grammar and context.</p></div>', unsafe_allow_html=True)
        st.code("   |   ".join(" ".join(word) for word in words) if words else "Type a phrase to begin")
    with col_b:
        st.markdown('<div class="panel"><div class="eyebrow">Phrase snapshot</div><h3>Quick text stats</h3><p>Useful for exploring how language tools split and count text.</p></div>', unsafe_allow_html=True)
        st.metric("Words", len(words))
        st.metric("Characters", len(phrase))
    st.subheader("Word frequency")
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
        mark_complete("text")
        st.success("Text tools task complete.")


else:
    page_heading("LEARNING MAP / DOMAINS", "A broader view of signing", "Connect language learning with access, technology, and the people who shape a living language.")
    domain_rows = [
        ("Language & culture", "ASL vocabulary, grammar, regional variation, and Deaf culture."),
        ("Computer vision", "Pixels, lighting, framing, and image features used in vision systems."),
        ("Language technology", "Text processing and why written English is not a direct translation of ASL."),
        ("Accessibility & ethics", "Consent, representation, privacy, and the limits of automated interpretation."),
    ]
    for domain, description in domain_rows:
        st.markdown(f'<div class="panel"><div class="eyebrow">LEARNING DOMAIN</div><h3>{domain}</h3><p>{description}</p></div>', unsafe_allow_html=True)
        st.write("")
    st.subheader("Starter tasks")
    task_list = [
        ("library", "Explore the ASL sign library"),
        ("practice", "Get a practice question correct"),
        ("vision", "Process an image in the camera lab"),
        ("text", "Explore phrase and fingerspelling tools"),
        ("reflection", "Review technology limits and accessibility"),
    ]
    for task_id, label in task_list:
        col_label, col_button = st.columns([4, 1])
        col_label.write(("✓ " if task_id in st.session_state.completed_tasks else "○ ") + label)
        if task_id == "reflection" and task_id not in st.session_state.completed_tasks:
            if col_button.button("Complete", key="complete_reflection"):
                mark_complete(task_id)
                st.rerun()
    st.info("Good sign-language technology is developed with Deaf communities, tested across real signing variation, and clear about uncertainty. Automatic recognition is not included in this demo.")
