# AI Study Assistant

A Streamlit study app that answers from uploaded lecture notes, generates practice quizzes and tracks scores. Python 3.10+ is required.

## Setup (PowerShell)

Run these commands from this folder.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Put your Gemini API key in `GEMINI_API_KEY` and save. Keep the file private. You can change `GEMINI_MODEL` if your account uses another available model.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit. Upload a text-based PDF or UTF-8 TXT file, enter a topic and select **Index notes**. The first embedding run downloads Chroma's default model. Scanned PDFs need OCR before upload. Uploading the same filename replaces its indexed chunks.

## Try the included example

```powershell
.\.venv\Scripts\python.exe seed_demo.py
```

Then select Operating systems in the sidebar and ask “What is a mutex?” Try “What is the capital of Peru?” to check refusal. Generate a quiz, answer each question, and save the score to populate the dashboard.

## Tests and evaluation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe seed_demo.py
.\.venv\Scripts\python.exe evaluate.py
.\.venv\Scripts\python.exe evaluate.py --live
```

The live command calls Gemini and consumes quota. Evaluation uses the included 20-question example and writes `evaluation_results.json`. For your own lecture notes, replace the questions and expected phrases in `evaluate.py` and update its source name and denominators. Manually check answer correctness and five generated quizzes as described in REPORT.md.

## Structure

- `app.py` — Streamlit chat, quiz and dashboard
- `src/notes.py` — extraction, chunking and Chroma retrieval
- `src/agent.py` — bounded action loop, grounding and quiz tools
- `src/scores.py` — persistent scores and weak-topic calculation
- `data/chroma/` — local index, created automatically
- `data/scores.json` — persistent quiz scores
- `tests/` — unit tests
- `REPORT.md` — design, evaluation and limitations

## Data handling

Notes and scores are stored locally in the index and JSON file. Relevant note excerpts and questions are sent to Gemini for generation. Check the current Google terms for your API plan before uploading course material. Free-tier prompts may be used to improve Google products. Avoid private or sensitive material. Tool results are logged to the terminal and can contain note excerpts.

The app is intended for one local user. It has no authentication or multi-user storage. Do not expose it publicly as-is.
