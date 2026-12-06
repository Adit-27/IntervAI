# IntervAI — Generative AI-Powered Personalized Interview Coach

IntervAI is a Streamlit web application that conducts personalized mock interviews using a candidate's resume and target job role. It uses Google's pretrained Gemini model through the Gemini API to generate interview questions, evaluate answers as structured JSON, adapt question difficulty, and produce a final performance report.

## Features

- **Resume-aware questions:** Upload a PDF resume and enter a target role and optional job description.
- **Four interview modes:** HR, Technical, Managerial, and Stress interviews.
- **Adaptive difficulty:** The next question's difficulty responds to the candidate's performance.
- **Structured feedback:** Answers are evaluated for relevance, technical accuracy, completeness, and clarity.
- **Final report:** Summarizes overall/category scores, strengths, weaknesses, recommendations, and practice topics.
- **Validation tests:** Unit tests cover the LLM response-validation layer.

## Tech stack

- Python
- Streamlit
- Google Gemini API (`google-genai`)
- pypdf
- python-dotenv

## Project structure

```text
IntervAI/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── utils/
│   ├── evaluator.py
│   ├── llm.py
│   ├── pdf_parser.py
│   └── prompts.py
└── tests/
    └── test_llm.py
```

## Setup and run locally

1. **Clone the repository**
   ```bash
   git clone https://github.com/Adit-27/IntervAI.git
   cd IntervAI
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your Gemini API key**

   Copy `.env.example` to `.env` and add your own key:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
   Obtain an API key from [Google AI Studio](https://aistudio.google.com/apikey). Never commit `.env` or share your API key.

5. **Launch the app**
   ```bash
   streamlit run app.py
   ```

## Run tests

From the repository root:
```bash
python -m unittest discover -s tests -v
```

## How it works

1. The candidate uploads a text-based PDF resume and configures the target role, interview mode, question count, and starting difficulty.
2. IntervAI extracts and cleans resume text.
3. Gemini generates one personalized question at a time using the resume, role, interview mode, difficulty, and interview history.
4. Gemini evaluates each submitted answer and returns structured feedback.
5. The application updates the next question's difficulty and repeats the process.
6. After the final question, Gemini generates a consolidated performance report.

## Security

- `.env` is excluded from version control.
- Use `.env.example` as a template; provide your own Gemini API key locally.
- Do not commit API keys, credentials, or private candidate resumes.

## Project author

**Adit Gupta**  
B.Tech CSE (Data Science), UPES
