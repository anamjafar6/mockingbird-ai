import json
import os
from dotenv import load_dotenv
import streamlit as st
from services.llm_service import (
    INTERVIEW_STAGES,
    evaluate_interview_answer,
    evaluate_interview_audio,
    extract_resume_text,
    generate_final_interview_report,
    generate_interview_question,
    generate_mock_interview_question,
    synthesize_question_audio,
)

load_dotenv()

st.set_page_config(
    page_title="Mockingbird — AI Mock Interview Studio",
    page_icon="🐦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Mockingbird Theme — purple / pink, high contrast
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

      :root {
        --bg: #F6F3FF;
        --card: #FFFFFF;
        --primary: #6D28D9;
        --primary-dark: #5B21B6;
        --deep: #2E1065;
        --accent: #EC4899;
        --tint-purple: #EDE9FE;
        --tint-pink: #FDF2F8;
        --text: #1F1535;
        --muted: #6B6485;
        --border: #E4DDF5;
        --ok: #10B981;
        --warn: #F59E0B;
      }

      html, body, .stApp, [class*="css"] { font-family: 'Inter', sans-serif; }
      h1, h2, h3, h4, .cadence-title, .step-title { font-family: 'Plus Jakarta Sans', sans-serif; }

      .stApp { background-color: var(--bg); color: var(--text); }
      .block-container { padding-top: 1.5rem; padding-bottom: 3rem; max-width: 1180px; }

      /* Sidebar */
      [data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid var(--border);
      }
      [data-testid="stSidebar"] * { color: var(--text); }

      /* Header */
      .cadence-header {
        background: linear-gradient(135deg, #2E1065 0%, #6D28D9 60%, #EC4899 130%);
        border-radius: 20px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.2rem;
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        box-shadow: 0 10px 30px rgba(109, 40, 217, 0.25);
      }
      .cadence-header .cadence-kicker { color: #F9A8D4; }
      .cadence-header .cadence-title { color: #FFFFFF; }
      .cadence-header .cadence-sub { color: #DDD6FE; }

      .cadence-kicker {
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: var(--accent);
        margin-bottom: 0.25rem;
      }
      .cadence-title {
        font-size: 2rem;
        font-weight: 800;
        color: var(--deep);
        margin: 0;
        line-height: 1.15;
      }
      .cadence-sub { color: var(--muted); font-size: 0.94rem; margin: 0.3rem 0 0 0; }

      /* Pills */
      .pill {
        font-size: 0.8rem;
        font-weight: 600;
        padding: 0.35rem 0.8rem;
        border-radius: 999px;
        border: 1px solid rgba(255,255,255,0.35);
        background: rgba(255,255,255,0.15);
        color: #FFFFFF;
      }
      .pill-ok { background: #D1FAE5; border-color: #6EE7B7; color: #065F46; }
      .pill-warn { background: #FEF3C7; border-color: #FCD34D; color: #92400E; }

      /* Stepper */
      .stepper-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.7rem;
        margin-bottom: 1.2rem;
      }
      @media (max-width: 820px) {
        .stepper-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      }
      .step-box {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 0.8rem 0.95rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
      }
      .step-box:hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(109,40,217,0.12); }
      .step-box.active {
        border: 2px solid var(--primary);
        background: var(--tint-purple);
      }
      .step-box.done {
        border-color: #6EE7B7;
        background: #ECFDF5;
      }
      .step-label {
        font-size: 0.7rem;
        font-weight: 700;
        color: var(--muted);
        text-transform: uppercase;
        letter-spacing: 0.06em;
      }
      .step-box.active .step-label { color: var(--primary); }
      .step-title { font-size: 0.92rem; font-weight: 700; color: var(--text); margin-top: 0.15rem; }

      /* Cards */
      .panel-card {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 18px;
        padding: 1.4rem 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 4px 16px rgba(46, 16, 101, 0.06);
        animation: fadeUp 0.35s ease;
      }
      @keyframes fadeUp {
        from { opacity: 0; transform: translateY(8px); }
        to { opacity: 1; transform: translateY(0); }
      }

      /* Hero (empty state) */
      .hero-card {
        text-align: center;
        padding: 2.8rem 1.5rem;
        background:
          radial-gradient(circle at 15% 20%, rgba(236,72,153,0.10), transparent 45%),
          radial-gradient(circle at 85% 80%, rgba(109,40,217,0.12), transparent 45%),
          #FFFFFF;
      }
      .hero-icon { font-size: 2.6rem; margin-bottom: 0.4rem; }
      .hero-title { font-size: 1.6rem; font-weight: 800; color: var(--deep); margin: 0.2rem 0 0.5rem 0; }
      .hero-steps {
        display: flex; flex-wrap: wrap; justify-content: center; gap: 0.6rem; margin-top: 1.2rem;
      }
      .hero-step {
        background: var(--tint-purple);
        color: var(--primary-dark);
        font-size: 0.82rem;
        font-weight: 600;
        padding: 0.4rem 0.85rem;
        border-radius: 999px;
      }
      .hero-step.pink { background: var(--tint-pink); color: #BE185D; }

      /* Chips */
      .chip-row { display: flex; flex-wrap: wrap; gap: 0.45rem; margin-bottom: 0.8rem; }
      .chip {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--primary-dark);
        background: var(--tint-purple);
        border-radius: 8px;
        padding: 0.28rem 0.65rem;
      }
      .chip:first-child { background: var(--tint-pink); color: #BE185D; }

      .question-text {
        font-size: 1.1rem;
        line-height: 1.7;
        color: var(--text);
        margin: 0.25rem 0 1rem 0;
        font-weight: 500;
      }

      /* Score */
      .score-box {
        display: flex;
        align-items: center;
        justify-content: space-between;
        background: linear-gradient(135deg, var(--tint-purple), var(--tint-pink));
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 0.9rem 1.2rem;
        margin-bottom: 0.9rem;
      }
      .score-val {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.7rem;
        font-weight: 800;
        color: var(--primary);
      }

      .sample-quote {
        background: var(--tint-purple);
        border-left: 4px solid var(--accent);
        border-radius: 0 12px 12px 0;
        padding: 0.9rem 1.1rem;
        color: var(--text);
        line-height: 1.65;
      }

      /* Buttons */
      .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        transition: transform 0.15s ease, box-shadow 0.15s ease;
        border: 1px solid var(--border);
      }
      .stButton > button:hover {
        transform: translateY(-1px);
        border-color: var(--primary);
        color: var(--primary);
      }
      .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #6D28D9, #A21CAF 70%, #EC4899);
        color: #FFFFFF;
        border: none;
        box-shadow: 0 4px 14px rgba(109, 40, 217, 0.3);
      }
      .stButton > button[kind="primary"]:hover {
        color: #FFFFFF;
        box-shadow: 0 6px 20px rgba(236, 72, 153, 0.35);
      }

      /* Tabs */
      button[data-baseweb="tab"] { font-weight: 600; color: var(--muted); }
      button[data-baseweb="tab"][aria-selected="true"] { color: var(--primary); }
      [data-baseweb="tab-highlight"] { background-color: var(--accent) !important; }

      /* Metrics */
      [data-testid="stMetric"] {
        background: var(--card);
        border: 1px solid var(--border);
        border-radius: 14px;
        padding: 0.6rem 0.9rem;
      }
      [data-testid="stMetricValue"] { color: var(--primary); font-weight: 800; }
    </style>
    """,
    unsafe_allow_html=True,
)

has_key = bool(os.getenv("GEMINI_API_KEY", "").strip())

# ---------------------------------------------------------------------------
# Session State (preserved keys & turn isolation)
# ---------------------------------------------------------------------------
for key, default in [
    ("current_question", None),
    ("current_question_audio", None),
    ("current_feedback", None),
    ("question_counter", 0),
    ("asked_questions", []),
    ("stage_index", 0),
    ("interview_history", []),
    ("final_report", None),
    ("last_evaluated_answer_text", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ---------------------------------------------------------------------------
# Sidebar — Setup & Controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown('<div class="cadence-kicker">Setup</div>', unsafe_allow_html=True)
    st.markdown("### Interview Controls")

    mode = st.radio(
        "Interview Mode",
        ["Practice Drill", "Mock Interview Session"],
        key="interview_mode",
    )
    category = st.selectbox("Category", ["Technical", "HR"], key="category_select")
    role = st.selectbox(
        "Target Role",
        ["Data Analyst", "Data Scientist", "AI/ML Intern"],
        key="role_select",
    )
    difficulty = st.selectbox(
        "Difficulty",
        ["Beginner", "Intermediate", "Advanced"],
        key="difficulty_select",
    )
    resume_file = st.file_uploader(
        "Upload Resume (PDF or TXT, optional)",
        type=["pdf", "txt"],
        key="resume_uploader",
    )

    if mode == "Mock Interview Session":
        st.divider()
        if st.button("Reset Session", key="mock_reset_btn", use_container_width=True):
            st.session_state.current_question = None
            st.session_state.current_question_audio = None
            st.session_state.current_feedback = None
            st.session_state.question_counter += 1
            st.session_state.stage_index = 0
            st.session_state.interview_history = []
            st.session_state.final_report = None
            st.rerun()

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _get_resume_text_if_any() -> str | None:
    if resume_file is None:
        return None
    return extract_resume_text(
        file_bytes=resume_file.getvalue(),
        filename=resume_file.name,
    )


def _set_question_and_audio(question_obj) -> None:
    st.session_state.current_question = question_obj
    if question_obj.question not in st.session_state.asked_questions:
        st.session_state.asked_questions.append(question_obj.question)
    st.session_state.current_feedback = None
    st.session_state.current_question_audio = None
    st.session_state.question_counter += 1
    try:
        st.session_state.current_question_audio = synthesize_question_audio(
            question_obj.question
        )
    except Exception:
        st.session_state.current_question_audio = None


def _record_mock_turn(stage_name: str, question_text: str, answer_text: str, fb) -> None:
    turn_id = st.session_state.question_counter
    entry = {
        "turn_id": turn_id,
        "stage": stage_name,
        "question": question_text,
        "answer": answer_text,
        "score": fb.score,
        "improvements": fb.improvements,
    }
    for idx, existing in enumerate(st.session_state.interview_history):
        if existing.get("turn_id") == turn_id:
            st.session_state.interview_history[idx] = entry
            return
    st.session_state.interview_history.append(entry)


def _start_or_next_mock_question(follow_up: bool = False) -> None:
    resume_text = _get_resume_text_if_any()
    stage = INTERVIEW_STAGES[
        min(st.session_state.stage_index, len(INTERVIEW_STAGES) - 1)
    ]
    new_question = generate_mock_interview_question(
        category=category,
        role=role,
        difficulty=difficulty,
        stage=stage,
        conversation_history=st.session_state.interview_history,
        resume_text=resume_text,
        follow_up=follow_up,
    )
    _set_question_and_audio(new_question)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
key_pill = (
    '<span class="pill pill-ok">API Key Ready</span>'
    if has_key
    else '<span class="pill pill-warn">API Key Missing</span>'
)

st.markdown(
    f"""
    <div class="cadence-header">
      <div>
        <div class="cadence-kicker">AI Mock Interview Studio</div>
        <h1 class="cadence-title">🐦 Mockingbird</h1>
        <p class="cadence-sub">{mode} · {role} · {category} · {difficulty}</p>
      </div>
      <div style="display:flex; gap:0.5rem; flex-wrap:wrap;">
        {key_pill}
        <span class="pill">Turns: {len(st.session_state.interview_history)}</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Mode Bar + Stage Stepper
# ---------------------------------------------------------------------------
if mode == "Practice Drill":
    c_btn, c_txt = st.columns([1.4, 3.6])
    with c_btn:
        if st.button(
            "Generate Question",
            key="generate_question_btn",
            type="primary",
            use_container_width=True,
        ):
            if not has_key:
                st.error("Please add GEMINI_API_KEY to your .env file first.")
            else:
                with st.spinner("Generating interview question..."):
                    try:
                        resume_text = _get_resume_text_if_any()
                        new_question = generate_interview_question(
                            category=category,
                            role=role,
                            difficulty=difficulty,
                            recent_questions=st.session_state.asked_questions,
                            resume_text=resume_text,
                        )
                        _set_question_and_audio(new_question)
                    except Exception as exc:
                        st.error(f"Could not generate question: {exc}")
    with c_txt:
        st.caption(
            "Single-question drill mode. Upload a PDF/TXT resume in the sidebar for grounded questions."
        )
else:
    active_idx = min(st.session_state.stage_index, len(INTERVIEW_STAGES) - 1)
    current_stage = INTERVIEW_STAGES[active_idx]
    completed_stages = {t.get("stage") for t in st.session_state.interview_history}

    stepper = ['<div class="stepper-grid">']
    for i, label in enumerate(INTERVIEW_STAGES):
        cls = "step-box"
        if i == active_idx:
            cls += " active"
        elif label in completed_stages:
            cls += " done"
        stepper.append(
            f'<div class="{cls}"><div class="step-label">Stage {i + 1}</div>'
            f'<div class="step-title">{label}</div></div>'
        )
    stepper.append("</div>")
    st.markdown("".join(stepper), unsafe_allow_html=True)

    c_start, c_m1, c_m2 = st.columns([2, 1, 1])
    with c_start:
        btn_label = (
            "Start Mock Interview"
            if st.session_state.current_question is None
            and not st.session_state.interview_history
            else "Next Stage Question"
        )
        if st.button(
            btn_label, key="mock_next_btn", type="primary", use_container_width=True
        ):
            if not has_key:
                st.error("Please add GEMINI_API_KEY to your .env file first.")
            else:
                with st.spinner(f"Preparing {current_stage} question..."):
                    try:
                        st.session_state.final_report = None
                        _start_or_next_mock_question(follow_up=False)
                    except Exception as exc:
                        st.error(f"Could not generate mock question: {exc}")
    with c_m1:
        st.metric("Stage", f"{active_idx + 1}/{len(INTERVIEW_STAGES)}")
    with c_m2:
        avg_score = (
            sum(t.get("score", 0) for t in st.session_state.interview_history)
            / len(st.session_state.interview_history)
            if st.session_state.interview_history
            else 0.0
        )
        st.metric(
            "Avg Score",
            f"{avg_score:.1f}/10" if st.session_state.interview_history else "—",
        )

# ---------------------------------------------------------------------------
# Workspace
# ---------------------------------------------------------------------------
if st.session_state.current_question is None:
    st.markdown(
        """
        <div class="panel-card hero-card">
          <div class="hero-icon">🎙️</div>
          <div class="cadence-kicker">Ready when you are</div>
          <h3 class="hero-title">Practice the interview before it counts</h3>
          <p class="cadence-sub">
            Click <strong>Start Mock Interview</strong> or <strong>Generate Question</strong> to begin.
          </p>
          <div class="hero-steps">
            <span class="hero-step">1 · Get a question</span>
            <span class="hero-step pink">2 · Answer by text or voice</span>
            <span class="hero-step">3 · Get scored feedback</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    q = st.session_state.current_question
    q_num = st.session_state.question_counter
    left, right = st.columns([1.15, 0.95], gap="large")

    with left:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        st.markdown(
            f"""
            <div class="chip-row">
              <span class="chip">Q#{q_num}</span>
              <span class="chip">{q.topic}</span>
              <span class="chip">{q.focus_area}</span>
            </div>
            <p class="question-text">{q.question}</p>
            """,
            unsafe_allow_html=True,
        )

        if st.session_state.current_question_audio:
            st.audio(st.session_state.current_question_audio, format="audio/mp3")

        tab_text, tab_voice = st.tabs(["Text Answer", "Voice Answer"])
        with tab_text:
            user_answer = st.text_area(
                "Your Answer",
                placeholder="Type or paste your interview answer here...",
                height=140,
                key=f"user_answer_input_{q_num}",
            )
        with tab_voice:
            audio_value = st.audio_input(
                "Record your spoken answer",
                key=f"voice_answer_input_{q_num}",
            )

        eval_source = st.radio(
            "Evaluate Using",
            ["Auto (Voice if recorded, else Text)", "Text Only", "Voice Only"],
            horizontal=True,
            key=f"eval_source_{q_num}",
        )

        if st.button(
            "Evaluate Answer",
            key="evaluate_answer_btn",
            type="primary",
            use_container_width=True,
        ):
            if not has_key:
                st.error("Please add GEMINI_API_KEY to your .env file first.")
            else:
                use_voice = (eval_source == "Voice Only") or (
                    eval_source == "Auto (Voice if recorded, else Text)"
                    and audio_value is not None
                )
                use_text = (eval_source == "Text Only") or (
                    eval_source == "Auto (Voice if recorded, else Text)"
                    and audio_value is None
                    and bool(user_answer.strip())
                )

                if use_voice:
                    if audio_value is None:
                        st.warning("Please record your voice answer first.")
                    else:
                        with st.spinner("Evaluating your spoken answer..."):
                            try:
                                audio_bytes = audio_value.getvalue()
                                mime_type = (
                                    getattr(audio_value, "type", None) or "audio/wav"
                                )
                                fb = evaluate_interview_audio(
                                    question=q.question,
                                    audio_bytes=audio_bytes,
                                    role=role,
                                    category=category,
                                    mime_type=mime_type,
                                )
                                st.session_state.current_feedback = fb
                                transcript_or_note = (
                                    fb.spoken_transcript or "[Voice answer evaluated]"
                                )
                                st.session_state.last_evaluated_answer_text = (
                                    transcript_or_note
                                )
                                if mode == "Mock Interview Session":
                                    stage_name = INTERVIEW_STAGES[
                                        min(
                                            st.session_state.stage_index,
                                            len(INTERVIEW_STAGES) - 1,
                                        )
                                    ]
                                    _record_mock_turn(
                                        stage_name, q.question, transcript_or_note, fb
                                    )
                            except Exception as exc:
                                st.error(f"Could not evaluate audio answer: {exc}")
                elif use_text and user_answer.strip():
                    with st.spinner("Evaluating your answer..."):
                        try:
                            cleaned = user_answer.strip()
                            fb = evaluate_interview_answer(
                                question=q.question,
                                user_answer=cleaned,
                                role=role,
                                category=category,
                            )
                            st.session_state.current_feedback = fb
                            st.session_state.last_evaluated_answer_text = cleaned
                            if mode == "Mock Interview Session":
                                stage_name = INTERVIEW_STAGES[
                                    min(
                                        st.session_state.stage_index,
                                        len(INTERVIEW_STAGES) - 1,
                                    )
                                ]
                                _record_mock_turn(stage_name, q.question, cleaned, fb)
                        except Exception as exc:
                            st.error(f"Could not evaluate answer: {exc}")
                else:
                    st.warning(
                        "Please type an answer or record your voice before evaluating."
                    )
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        if st.session_state.current_feedback is None:
            st.markdown('<div class="cadence-kicker">Feedback</div>', unsafe_allow_html=True)
            st.write(
                "Evaluate your text or voice response to see your score, transcript, "
                "strengths, improvements, and a stronger sample answer."
            )
        else:
            fb = st.session_state.current_feedback
            st.markdown(
                f"""
                <div class="score-box">
                  <div>
                    <div class="cadence-kicker" style="margin:0;">Evaluation</div>
                    <strong>Turn #{q_num} Feedback</strong>
                  </div>
                  <div class="score-val">{fb.score} / 10</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if fb.spoken_transcript:
                st.markdown("**Detected Transcript**")
                st.info(fb.spoken_transcript)

            st.markdown("**Strengths**")
            for item in fb.strengths:
                st.write(f"- {item}")

            st.markdown("**Improvements**")
            for item in fb.improvements:
                st.write(f"- {item}")

            st.markdown("**Improved Sample Answer**")
            st.markdown(
                f'<div class="sample-quote">{fb.improved_answer}</div>',
                unsafe_allow_html=True,
            )

            if mode == "Mock Interview Session":
                st.markdown("")
                c_fu, c_adv, c_end = st.columns(3)
                with c_fu:
                    if st.button(
                        "Ask Follow-Up",
                        key="mock_followup_btn",
                        use_container_width=True,
                    ):
                        with st.spinner("Generating follow-up probe..."):
                            try:
                                _start_or_next_mock_question(follow_up=True)
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Could not generate follow-up: {exc}")
                with c_adv:
                    if st.button(
                        "Advance Stage",
                        key="mock_advance_btn",
                        use_container_width=True,
                    ):
                        st.session_state.stage_index = min(
                            st.session_state.stage_index + 1,
                            len(INTERVIEW_STAGES) - 1,
                        )
                        with st.spinner("Moving to next stage..."):
                            try:
                                _start_or_next_mock_question(follow_up=False)
                                st.rerun()
                            except Exception as exc:
                                st.error(f"Could not advance stage: {exc}")
                with c_end:
                    if st.button(
                        "End & Get Report",
                        key="mock_report_btn",
                        use_container_width=True,
                    ):
                        if not st.session_state.interview_history:
                            st.warning("Evaluate at least one answer first.")
                        else:
                            with st.spinner("Generating final interview report..."):
                                try:
                                    st.session_state.final_report = (
                                        generate_final_interview_report(
                                            role=role,
                                            difficulty=difficulty,
                                            conversation_history=st.session_state.interview_history,
                                        )
                                    )
                                except Exception as exc:
                                    st.error(f"Could not generate report: {exc}")
        st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# History & Final Scorecard
# ---------------------------------------------------------------------------
if mode == "Mock Interview Session" and st.session_state.interview_history:
    with st.expander(
        f"Session Transcript ({len(st.session_state.interview_history)} turns)"
    ):
        for i, turn in enumerate(st.session_state.interview_history, start=1):
            st.markdown(
                f"**{i}. [{turn.get('stage')}] — {turn.get('score')}/10**"
            )
            st.write(f"Q: {turn.get('question')}")
            st.caption(f"A: {turn.get('answer')}")

if mode == "Mock Interview Session" and st.session_state.final_report is not None:
    rep = st.session_state.final_report
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.markdown(
        '<div class="cadence-kicker">Final Scorecard</div>', unsafe_allow_html=True
    )
    st.subheader("Final Mock Interview Scorecard")

    c_sc, c_vd = st.columns([1, 2.5])
    with c_sc:
        st.metric("Overall Score", f"{rep.overall_score:.1f} / 10")
    with c_vd:
        st.info(f"**Readiness Verdict:** {rep.readiness_verdict}")

    st.write(rep.executive_summary)

    rc1, rc2, rc3 = st.columns(3)
    with rc1:
        st.markdown("**Strongest Areas**")
        for item in rep.strongest_areas:
            st.write(f"- {item}")
    with rc2:
        st.markdown("**Top Weak Spots**")
        for item in rep.top_weak_spots:
            st.write(f"- {item}")
    with rc3:
        st.markdown("**Next Study Actions**")
        for item in rep.next_study_actions:
            st.write(f"- {item}")

    payload = json.dumps(
        {
            "product": "Mockingbird",
            "role": role,
            "difficulty": difficulty,
            "report": rep.model_dump() if hasattr(rep, "model_dump") else str(rep),
            "turns": st.session_state.interview_history,
        },
        indent=2,
    )
    st.download_button(
        "Download Scorecard (JSON)",
        data=payload,
        file_name="mockingbird_scorecard.json",
        mime="application/json",
    )
    st.markdown("</div>", unsafe_allow_html=True)