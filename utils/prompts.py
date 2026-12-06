"""
prompts.py
Centralized prompt templates for IntervAI's three LLM tasks:
question generation, answer evaluation, and adaptive next-question selection.

All prompts instruct Gemini to return strict JSON so the Streamlit app
can parse and render results reliably.
"""

import json


def build_question_prompt(resume_text, target_role, job_description,
                           interview_mode, history, difficulty):
    """
    history: list of dicts like
        {"question": ..., "answer": ..., "score": ...}
    """
    history_str = json.dumps(history, indent=2) if history else "No previous questions yet — this is the first question."

    return f"""
You are IntervAI, an AI interview coach conducting a {interview_mode} interview.

CANDIDATE RESUME:
{resume_text}

TARGET JOB ROLE: {target_role}

JOB DESCRIPTION (optional, may be empty): {job_description or "Not provided"}

INTERVIEW HISTORY SO FAR:
{history_str}

CURRENT DIFFICULTY LEVEL: {difficulty}

TASK:
Generate exactly ONE personalized interview question for this candidate.
- Base it on the candidate's actual resume content, the target role, and the
  interview mode ({interview_mode}).
- Do NOT repeat a question already asked (see history above).
- Match the current difficulty level.
- If relevant, reference specific projects, skills, or experience mentioned
  in the resume.

Respond with STRICT JSON only, no markdown fences, no extra text, in this
exact schema:
{{
  "question": "the interview question text",
  "focus_area": "short label, e.g. 'Machine Learning', 'Teamwork', 'DBMS'",
  "difficulty": "easy | medium | hard"
}}
"""


def build_evaluation_prompt(question, answer, resume_text, interview_mode):
    return f"""
You are IntervAI's evaluation engine. Evaluate the candidate's answer to an
interview question.

INTERVIEW MODE: {interview_mode}
QUESTION: {question}
CANDIDATE'S ANSWER: {answer}
RESUME CONTEXT (for relevance checking): {resume_text[:2000]}

TASK:
Evaluate the answer honestly and constructively. Do not just say right/wrong —
explain how the candidate can improve. Base "technical_accuracy" on domain
correctness; for HR/managerial questions where accuracy doesn't apply, score
it based on soundness of reasoning instead.

Respond with STRICT JSON only, no markdown fences, no extra text, in this
exact schema:
{{
  "overall_score": <number 0-10, one decimal>,
  "relevance": <number 0-10>,
  "technical_accuracy": <number 0-10>,
  "completeness": <number 0-10>,
  "clarity": <number 0-10>,
  "strengths": ["short bullet", "short bullet"],
  "weaknesses": ["short bullet", "short bullet"],
  "suggestions": ["short bullet", "short bullet"],
  "improved_answer": "a concise, stronger version of the candidate's answer",
  "next_difficulty": "easy | medium | hard"
}}
"""


def build_final_report_prompt(resume_text, target_role, interview_mode, history):
    history_str = json.dumps(history, indent=2)

    return f"""
You are IntervAI generating a final performance report for a candidate who
just completed a {interview_mode} interview for the role of {target_role}.

FULL INTERVIEW HISTORY (questions, answers, scores):
{history_str}

TASK:
Summarize overall performance across the interview.

Respond with STRICT JSON only, no markdown fences, no extra text, in this
exact schema:
{{
  "overall_score": <number 0-100>,
  "category_scores": {{
    "technical_knowledge": <0-10>,
    "communication": <0-10>,
    "relevance": <0-10>,
    "completeness": <0-10>,
    "problem_solving": <0-10>
  }},
  "strong_areas": ["...", "..."],
  "weak_areas": ["...", "..."],
  "recommendations": ["...", "...", "..."],
  "summary": "2-3 sentence AI-generated summary of performance",
  "practice_topics": ["...", "...", "..."]
}}
"""
