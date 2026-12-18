import io # Resume aur audio bytes ko in-memory stream mein handle karne ke liye
import os # environment variable for reading APis
import random
from pydantic import BaseModel
from dotenv import load_dotenv # for loading the data from .env into the environment
from google import genai # offiicial sdk to interact with google gemini API key
from google.genai import types  # to set structured output and config files

import time  # Temporary 503 spikes ke dauran thoda ruk kar retry karne ke liye

# load .env values right when the project starts
load_dotenv()

# Step1: Defining Schema (This way we tell Gemini in which format we want answers)
class InterviewQuestion(BaseModel):
    question: str # interview questions
    topic : str # which topic (eg: python, sql, communication)
    focus_area : str # what is interviewer is trying to check by this question

# Step 2: Creating helper function to get gemini client 
def get_gemini_client() -> genai.Client:
    # get gemini api key and remov extra space
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    # if api key not ound so show clear error
    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing, add it to your .env file")
    # if key found then return by creating gemini_client
    return genai.Client(api_key = api_key)


# Optional helper: Resume (PDF ya TXT) se text nikalne ke liye
def extract_resume_text(file_bytes: bytes, filename: str, max_chars: int = 3500) -> str:
    name = (filename or "").lower()
    if name.endswith(".txt"):
        text = file_bytes.decode("utf-8", errors="ignore").strip()
        return text[:max_chars]

    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF resume parhne ke liye `pip install pypdf` install karo.") from exc

        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
        combined = "\n".join(p for p in pages_text if p).strip()
        return combined[:max_chars]

    raise ValueError("Sirf PDF ya TXT resume supported hai.")


def generate_interview_question(
    category: str,
    role: str,
    difficulty: str,
    recent_questions: list[str] | None = None,
    resume_text: str | None = None,
    model: str = "gemini-3.5-flash-lite",
) -> InterviewQuestion:
    client = get_gemini_client()

    # Har call par thoda varied interview angle do taake ek hi topic repeat na ho
    angles = [
        "data cleaning, missing values, and edge cases",
        "SQL joins, indexing, window functions, or query optimization",
        "statistics, probability, distributions, or A/B testing",
        "model evaluation metrics, leakage, bias-variance, or deployment",
        "feature engineering, dimensionality reduction, or business trade-offs",
        "stakeholder communication, ambiguity, conflict resolution, or ownership",
    ]
    chosen_angle = random.choice(angles)

    avoid_block = ""
    if recent_questions:
        joined = "\n".join(f"- {q}" for q in recent_questions[-8:])
        avoid_block = f"\nDo NOT repeat or closely paraphrase these recent questions:\n{joined}\n"

    resume_block = ""
    if resume_text and resume_text.strip():
        resume_block = (
            "\nGround the question in this candidate's resume (projects, tools, or gaps) "
            "while staying relevant to the target role:\n"
            f"{resume_text.strip()[:3500]}\n"
        )

    prompt = (
        f"Generate ONE fresh, realistic {difficulty} {category} interview question "
        f"for a {role} candidate. Focus around: {chosen_angle}.\n"
        f"{resume_block}"
        f"{avoid_block}"
        f"Keep the question clear, practical, and suitable for a spoken mock interview."
    )

    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=InterviewQuestion,
                    temperature=0.95,
                ),
            )
            break
        except Exception as exc:
            if "503" in str(exc) and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    if response.parsed is not None:
        return response.parsed

    if response.text:
        return InterviewQuestion.model_validate_json(response.text)

    raise RuntimeError("Gemini returned an empty response while generating the question.")


# Optional helper: Sawal ko spoken MP3 audio mein convert karne ke liye
def synthesize_question_audio(question_text: str, lang: str = "en") -> bytes:
    try:
        from gtts import gTTS
    except ImportError as exc:
        raise RuntimeError("Question audio ke liye `pip install gTTS` install karo.") from exc

    buf = io.BytesIO()
    tts = gTTS(text=question_text, lang=lang)
    tts.write_to_fp(buf)
    return buf.getvalue()


# Step 4: Answer feedback ke liye schema
# Is se evaluation ka result hamesha structured format mein aayega
class AnswerFeedback(BaseModel):
    spoken_transcript: str | None = None  # Voice answer ka transcript (text mode mein None)
    score: int  # 1 se 10 ke darmiyan score
    strengths: list[str]  # Jawab ki achhi baatein
    improvements: list[str]  # Kya behtar ho sakta hai
    improved_answer: str  # Ek strong sample answer

# Step 5: Candidate ke jawab ko evaluate karne ka function
def evaluate_interview_answer(
    question: str,
    user_answer: str,
    role: str,
    category: str,
    model: str = "gemini-3.5-flash-lite",
) -> AnswerFeedback:
    client = get_gemini_client()

    prompt = (
        f"You are a supportive mock interview coach evaluating a {role} candidate "
        f"for a {category} question.\n"
        f"Question: {question}\n"
        f"Candidate Answer: {user_answer}\n"
        f"Give a fair score from 1 to 10, concise strengths, actionable "
        f"improvements, and a clear improved sample answer."
    )

    # Temporary 503 (high demand) aaye to 2 baar tak thoda wait kar ke dobara try karega
    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AnswerFeedback,
                    temperature=0.5,
                ),
            )
            break
        except Exception as exc:
            if "503" in str(exc) and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    if response.parsed is not None:
        return response.parsed

    if response.text:
        return AnswerFeedback.model_validate_json(response.text)

    raise RuntimeError("Gemini returned an empty response while evaluating the answer.")

# Step 6: Voice/audio jawab ko evaluate karne ka function
# Audio bytes ko Gemini Part ke tor par bhej kar transcript + structured feedback nikalta hai
def evaluate_interview_audio(
    question: str,
    audio_bytes: bytes,
    role: str,
    category: str,
    mime_type: str = "audio/wav",
    model: str = "gemini-3.5-flash-lite",
) -> AnswerFeedback:
    # Pehle client lo taake missing API key par foran clear error aaye
    client = get_gemini_client()

    # Audio bytes ko Gemini inline audio part mein convert karo
    audio_part = types.Part.from_bytes(
        data=audio_bytes,
        mime_type=mime_type,
    )

    # Coach ko audio sun kar evaluation aur transcript dene ki clear instruction do
    prompt = (
        f"You are a supportive mock interview coach evaluating a {role} candidate "
        f"for a {category} question.\n"
        f"Question: {question}\n"
        f"Listen to the candidate's spoken answer in the attached audio.\n"
        f"First transcribe what the candidate said clearly in 'spoken_transcript' "
        f"(note any filler words or clarity issues briefly if relevant), then give a "
        f"fair score from 1 to 10, concise strengths, actionable improvements "
        f"(including delivery/clarity if helpful), and a clear improved sample answer."
    )

    # Temporary 503 spikes aaye to 2 baar tak ruk kar retry karo
    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=[prompt, audio_part],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AnswerFeedback,
                    temperature=0.5,
                ),
            )
            break
        except Exception as exc:
            if "503" in str(exc) and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    # Structured parsed object mil jaye to wahi return karo
    if response.parsed is not None:
        return response.parsed

    # Agar raw JSON text aaya ho to schema ke mutabiq validate karke return karo
    if response.text:
        return AnswerFeedback.model_validate_json(response.text)

    # Khali response aaye to clear error throw karo
    raise RuntimeError("Gemini returned an empty response while evaluating the audio answer.")

INTERVIEW_STAGES = [
    "Intro & Warm-up",
    "Resume Deep-Dive",
    "Core Technical",
    "Behavioral & HR",
]


class FinalInterviewReport(BaseModel):
    overall_score: float  # 1 se 10 ke darmiyan average/overall mock score
    readiness_verdict: str  # e.g., "Needs Practice", "Borderline Ready", "Interview Ready"
    executive_summary: str
    strongest_areas: list[str]
    top_weak_spots: list[str]
    next_study_actions: list[str]


def generate_mock_interview_question(
    category: str,
    role: str,
    difficulty: str,
    stage: str,
    conversation_history: list[dict] | None = None,
    resume_text: str | None = None,
    follow_up: bool = False,
    model: str = "gemini-3.5-flash-lite",
) -> InterviewQuestion:
    client = get_gemini_client()

    history_block = ""
    if conversation_history:
        recent_turns = conversation_history[-4:]
        formatted = []
        for idx, turn in enumerate(recent_turns, start=1):
            answer_preview = (turn.get("answer") or "")[:280]
            formatted.append(
                f"Turn {idx} [{turn.get('stage', 'General')} | Score {turn.get('score', '?')}/10]:\n"
                f"Q: {turn.get('question', '')}\n"
                f"A: {answer_preview}"
            )
        history_block = "\nRecent interview turns:\n" + "\n\n".join(formatted) + "\n"

    resume_block = ""
    if resume_text and resume_text.strip():
        resume_block = (
            "\nCandidate Resume Excerpt:\n"
            f"{resume_text.strip()[:3500]}\n"
        )

    if follow_up and conversation_history:
        last_turn = conversation_history[-1]
        instruction = (
            f"Act as a realistic mock interviewer probing deeper on the candidate's last answer.\n"
            f"Last Question: {last_turn.get('question', '')}\n"
            f"Last Answer: {(last_turn.get('answer') or '')[:400]}\n"
            f"Ask ONE sharp follow-up question that tests trade-offs, edge cases, or claims they made."
        )
    elif stage == "Intro & Warm-up":
        instruction = (
            f"Start the mock interview for a {role} ({difficulty}) candidate. "
            f"Ask a natural opening question (e.g., introduce yourself and connect background to {role})."
        )
    elif stage == "Resume Deep-Dive":
        instruction = (
            f"Ask ONE targeted {difficulty} question about a specific project, metric, or tool "
            f"from the candidate's resume (or if no resume is provided, ask about an end-to-end project they built)."
        )
    elif stage == "Behavioral & HR":
        instruction = (
            f"Ask ONE realistic {difficulty} Behavioral/HR interview question "
            f"(ownership, disagreement, ambiguity, or failure) tailored to {role}."
        )
    else:
        instruction = (
            f"Ask ONE fresh {difficulty} {category} core technical question for a {role} candidate "
            f"that was NOT already covered in the recent turns."
        )

    prompt = (
        f"You are conducting a structured mock interview for a {role} role.\n"
        f"Current Stage: {stage}\n"
        f"{instruction}\n"
        f"{resume_block}"
        f"{history_block}"
        f"Keep the question concise, realistic, and suitable for spoken answers."
    )

    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=InterviewQuestion,
                    temperature=0.85 if not follow_up else 0.7,
                ),
            )
            break
        except Exception as exc:
            if "503" in str(exc) and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    if response.parsed is not None:
        return response.parsed

    if response.text:
        return InterviewQuestion.model_validate_json(response.text)

    raise RuntimeError("Gemini returned an empty response while generating the mock question.")


def generate_final_interview_report(
    role: str,
    difficulty: str,
    conversation_history: list[dict],
    model: str = "gemini-3.5-flash-lite",
) -> FinalInterviewReport:
    client = get_gemini_client()

    turns_text = []
    for idx, turn in enumerate(conversation_history, start=1):
        turns_text.append(
            f"{idx}. Stage: {turn.get('stage', 'General')} | Score: {turn.get('score', 0)}/10\n"
            f"   Q: {turn.get('question', '')}\n"
            f"   A: {(turn.get('answer') or '')[:350]}\n"
            f"   Improvements: {', '.join(turn.get('improvements') or [])}"
        )

    prompt = (
        f"You are a hiring manager writing a final mock interview scorecard for a "
        f"{difficulty} {role} candidate.\n"
        f"Review all completed turns below and provide an honest, structured report:\n\n"
        + "\n\n".join(turns_text)
    )

    max_retries = 2
    for attempt in range(max_retries + 1):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=FinalInterviewReport,
                    temperature=0.4,
                ),
            )
            break
        except Exception as exc:
            if "503" in str(exc) and attempt < max_retries:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise

    if response.parsed is not None:
        return response.parsed

    if response.text:
        return FinalInterviewReport.model_validate_json(response.text)

    raise RuntimeError("Gemini returned an empty response while generating the final report.")