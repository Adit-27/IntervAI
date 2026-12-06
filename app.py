"""
app.py
IntervAI - Generative AI-Powered Personalized Interview Coach
Main Streamlit application.

Run with:  streamlit run app.py
"""

import streamlit as st
from dotenv import load_dotenv

from utils.pdf_parser import process_resume, ResumeParsingError
from utils.prompts import (
    build_question_prompt,
    build_evaluation_prompt,
    build_final_report_prompt,
)
from utils.llm import (
    generate_json,
    LLMError,
    validate_evaluation_response,
    validate_question_response,
    validate_report_response,
)
from utils.evaluator import decide_next_difficulty, compact_history, average_category_scores

load_dotenv()

st.set_page_config(page_title="IntervAI", page_icon="🎯", layout="centered")

INTERVIEW_MODES = ["HR Interview", "Technical Interview", "Managerial Interview", "Stress Interview"]

# ---------------------------------------------------------------------------
# Session state initialization
# ---------------------------------------------------------------------------
defaults = {
    "stage": "home",          # home -> setup -> interview -> dashboard
    "resume_text": "",
    "target_role": "",
    "job_description": "",
    "interview_mode": INTERVIEW_MODES[0],
    "num_questions": 5,
    "difficulty": "medium",
    "history": [],             # list of {question, answer, evaluation}
    "current_question": None,
    "question_count": 0,
    "final_report": None,
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


def reset_interview():
    for key, value in defaults.items():
        st.session_state[key] = value


# ---------------------------------------------------------------------------
# HOME
# ---------------------------------------------------------------------------
def render_home():
    st.title("🎯 IntervAI")
    st.subheader("Your Generative AI-Powered Personalized Interview Coach")
    st.write(
        "IntervAI simulates a real interview based on your resume and target "
        "role, evaluates your answers with an LLM, and adapts each new "
        "question to your performance — then gives you a full performance "
        "report at the end."
    )
    st.markdown("---")
    if st.button("🚀 Start Interview", use_container_width=True, type="primary"):
        st.session_state.stage = "setup"
        st.rerun()


# ---------------------------------------------------------------------------
# SETUP
# ---------------------------------------------------------------------------
def render_setup():
    st.title("Setup Your Interview")

    uploaded_file = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
    target_role = st.text_input("Target Job Role", placeholder="e.g. Data Scientist")
    job_description = st.text_area("Job Description (optional)", height=120)
    interview_mode = st.selectbox("Interview Mode", INTERVIEW_MODES)
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)
    difficulty = st.selectbox("Starting Difficulty", ["easy", "medium", "hard"], index=1)

    if st.button("Begin Interview", type="primary"):
        if not uploaded_file:
            st.error("Please upload your resume as a PDF.")
            return
        if not target_role.strip():
            st.error("Please enter a target job role.")
            return

        try:
            resume_text = process_resume(uploaded_file)
        except ResumeParsingError as exc:
            st.error(f"Resume error: {exc}")
            return

        st.session_state.resume_text = resume_text
        st.session_state.target_role = target_role.strip()
        st.session_state.job_description = job_description.strip()
        st.session_state.interview_mode = interview_mode
        st.session_state.num_questions = num_questions
        st.session_state.difficulty = difficulty
        st.session_state.stage = "interview"
        st.rerun()


# ---------------------------------------------------------------------------
# INTERVIEW
# ---------------------------------------------------------------------------
def fetch_next_question():
    prompt = build_question_prompt(
        resume_text=st.session_state.resume_text,
        target_role=st.session_state.target_role,
        job_description=st.session_state.job_description,
        interview_mode=st.session_state.interview_mode,
        history=compact_history(st.session_state.history),
        difficulty=st.session_state.difficulty,
    )
    return validate_question_response(generate_json(prompt))


def render_evaluation_feedback(evaluation):
    st.markdown("---")
    st.markdown(f"**Overall Score: {evaluation.get('overall_score')}/10**")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Relevance", evaluation.get("relevance"))
    c2.metric("Technical Accuracy", evaluation.get("technical_accuracy"))
    c3.metric("Completeness", evaluation.get("completeness"))
    c4.metric("Clarity", evaluation.get("clarity"))

    st.markdown("**Strengths**")
    for strength in evaluation.get("strengths", []):
        st.markdown(f"- {strength}")
    st.markdown("**Weaknesses**")
    for weakness in evaluation.get("weaknesses", []):
        st.markdown(f"- {weakness}")
    st.markdown("**Suggestions**")
    for suggestion in evaluation.get("suggestions", []):
        st.markdown(f"- {suggestion}")
    st.markdown("**Improved Answer**")
    st.info(evaluation.get("improved_answer", ""))


def render_interview():
    if st.session_state.question_count >= st.session_state.num_questions:
        st.title("Interview Complete")
        st.success("You have completed all interview questions.")
        if st.session_state.history:
            render_evaluation_feedback(st.session_state.history[-1]["evaluation"])
        st.markdown("---")
        if st.button("View Final Report", type="primary"):
            st.session_state.stage = "dashboard"
            st.rerun()
        return

    st.title(f"Question {st.session_state.question_count + 1} of {st.session_state.num_questions}")
    st.caption(f"{st.session_state.interview_mode} • Difficulty: {st.session_state.difficulty}")

    if st.session_state.current_question is None:
        with st.spinner("IntervAI is preparing your next question..."):
            try:
                st.session_state.current_question = fetch_next_question()
            except LLMError as exc:
                st.error(f"Could not generate a question: {exc}")
                return

    q = st.session_state.current_question
    st.markdown(f"### {q['question']}")
    st.caption(f"Focus area: {q.get('focus_area', 'General')}")

    answer = st.text_area("Your Answer", height=180, key=f"answer_{st.session_state.question_count}")

    if st.button("Submit Answer", type="primary"):
        if not answer.strip():
            st.error("Please enter an answer before submitting.")
            return

        with st.spinner("IntervAI is evaluating your answer..."):
            eval_prompt = build_evaluation_prompt(
                question=q["question"],
                answer=answer,
                resume_text=st.session_state.resume_text,
                interview_mode=st.session_state.interview_mode,
            )
            try:
                evaluation = validate_evaluation_response(generate_json(eval_prompt))
            except LLMError as exc:
                st.error(f"Could not evaluate this answer: {exc}")
                return

        st.session_state.history.append({
            "question": q["question"],
            "answer": answer,
            "evaluation": evaluation,
        })

        score = float(evaluation.get("overall_score", 5))
        st.session_state.difficulty = decide_next_difficulty(
            score, evaluation.get("next_difficulty")
        )
        st.session_state.question_count += 1
        st.session_state.current_question = None
        st.rerun()

    # Show feedback for the most recently answered question, if any
    if st.session_state.history and st.session_state.question_count == len(st.session_state.history):
        render_evaluation_feedback(st.session_state.history[-1]["evaluation"])

# ---------------------------------------------------------------------------
# DASHBOARD / FINAL REPORT
# ---------------------------------------------------------------------------
def render_dashboard():
    st.title("📊 Final Performance Report")

    if st.session_state.final_report is None:
        with st.spinner("Generating your performance report..."):
            prompt = build_final_report_prompt(
                resume_text=st.session_state.resume_text,
                target_role=st.session_state.target_role,
                interview_mode=st.session_state.interview_mode,
                history=compact_history(st.session_state.history),
            )
            try:
                st.session_state.final_report = validate_report_response(
                    generate_json(prompt)
                )
            except LLMError as exc:
                st.error(f"Could not generate final report: {exc}")
                st.session_state.final_report = {
                    "overall_score": None,
                    "category_scores": average_category_scores(st.session_state.history),
                    "strong_areas": [],
                    "weak_areas": [],
                    "recommendations": [],
                    "summary": "Report generation failed; showing raw averages instead.",
                    "practice_topics": [],
                }

    report = st.session_state.final_report

    overall_score = report.get("overall_score")
    score_display = "N/A" if overall_score is None else f"{overall_score}/100"
    st.metric("Overall Score", score_display)

    st.markdown("### Category Scores")
    cats = report.get("category_scores", {})
    cols = st.columns(len(cats)) if cats else []
    for col, (name, val) in zip(cols, cats.items()):
        col.metric(name.replace("_", " ").title(), val)

    st.markdown("### Strong Areas")
    for s in report.get("strong_areas", []):
        st.markdown(f"- ✅ {s}")

    st.markdown("### Weak Areas")
    for w in report.get("weak_areas", []):
        st.markdown(f"- ⚠️ {w}")

    st.markdown("### AI Recommendations")
    for r in report.get("recommendations", []):
        st.markdown(f"- 💡 {r}")

    st.markdown("### Interview Summary")
    st.info(report.get("summary", ""))

    st.markdown("### Recommended Practice Topics")
    for t in report.get("practice_topics", []):
        st.markdown(f"- 📚 {t}")

    st.markdown("---")
    if st.button("Start a New Interview"):
        reset_interview()
        st.rerun()


# ---------------------------------------------------------------------------
# ROUTER
# ---------------------------------------------------------------------------
stage_router = {
    "home": render_home,
    "setup": render_setup,
    "interview": render_interview,
    "dashboard": render_dashboard,
}

stage_router[st.session_state.stage]()
