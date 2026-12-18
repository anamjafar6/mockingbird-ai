```markdown
# Mockingbird

Mockingbird is a mock interview web app built with Streamlit and the Gemini API. Candidates can practice single questions or run a staged interview session, answer by typing or recording voice, upload an optional resume for context, and export a scorecard at the end.

## What It Does

* Practice Drill mode for generating one question at a time with audio playback.
* Mock Interview Session mode across four stages: Intro, Resume Deep Dive, Technical, and Behavioral.
* Text and voice evaluation with follow up probes, stage advancement, and a final report.
* Optional PDF or TXT resume upload so prompts match a candidate's background.
* Turn keyed inputs and audio state so stale recordings or answers do not bleed into the next question.
* JSON scorecard download after completing a mock session.

## Project Layout

* `app.py`: Streamlit interface, session state, and evaluation flow.
* `services/llm_service.py`: Question generation, audio synthesis, resume parsing, answer/audio scoring, and final reports.
* `.streamlit/config.toml`: Light theme settings for the app.
* `.env.example`: Template for required environment variables.
* `requirements.txt`: Python dependencies.

## Setup

1. Clone the repository and open the project folder.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt

```

4. Copy `.env.example` to `.env` and set `GEMINI_API_KEY`.
5. Start the app:
```bash
streamlit run app.py

```



## Notes

* Do not commit `.env` or `.venv` to the repository.
* On Streamlit Community Cloud, add `GEMINI_API_KEY` under app secrets.

```

```
