<div align="center">

# AngloBot - Your English tutor, 24/7

**An AI-powered English tutor that runs its language, speech and translation models entirely on its own server.**

Final project for the BSc in Computer Engineering · Escola Superior de Tecnologia, Universidade Politécnica de Castelo Branco

[Português](README.pt-PT.md) · English

<img width="1920" height="1080" alt="4" src="https://github.com/user-attachments/assets/8d3519ab-b75b-4452-9692-7c798239c874" />

</div>

---

## What it is

AngloBot is a web app (installable as a PWA) for learning English from A1 to C2. It places each learner with an adaptive test, then guides them through a curriculum of lessons, unit progress checks and level exams. Along the way they get conversation practice, pronunciation feedback and written feedback.

Every AI component runs locally: the language model (Llama 3.1 8B via Ollama), speech recognition (Whisper), text-to-speech (Piper) and translation (Argos Translate). **No learner text or voice is sent to a cloud AI service.**

The design principle behind the tutor is **"the code leads, the model speaks"**. Lesson flow, exercise grading, moderation and language detection are deterministic code. The LLM only writes conversational replies, answers free questions and grades open writing and speaking.

## Features

### Account and security
- Sign-up with email verification, sign-in with username or email, and password reset by email
- Optional two-factor authentication (TOTP, RFC 6238) with a QR code and recovery codes
- hCaptcha on public forms and brute-force lockout with django-axes
- Messages designed against account enumeration
- "Sign out of all devices", data export (GDPR right of access) and account deletion

<img width="1920" height="945" alt="10" src="https://github.com/user-attachments/assets/9d1a692f-4fa8-436b-8f33-9f1a94e0bd91" />
<img width="1920" height="945" alt="11" src="https://github.com/user-attachments/assets/ef20b294-2165-44aa-a6b7-99c1b54ea16f" />
<img width="1920" height="945" alt="10" src="https://github.com/user-attachments/assets/75e12fc0-dfea-483e-854b-0aa6fcf1b26b" />
<img width="1920" height="945" alt="11" src="https://github.com/user-attachments/assets/9015d867-eae1-43f5-8ae0-a933fb8ce45c" />

### Onboarding and placement
- Native language, interface language, profile, English variant (British or American), tutor voice and interests
- Interface available in 5 languages: English (UK and US), European and Brazilian Portuguese, and Spanish
- **Adaptive placement test (CAT)** based on Item Response Theory (3-parameter logistic model) with MAP estimation. It ends after 12 to 18 questions, or when the standard error drops to 0.75 or below, and returns a CEFR level.

<img width="1920" height="1080" alt="1" src="https://github.com/user-attachments/assets/6ce2ca85-fdd6-4ad0-9176-4e4074a72cc6" />
<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/74222261-b584-4a6d-bf8b-0a71d6356517" />
<img width="1920" height="1080" alt="3" src="https://github.com/user-attachments/assets/5fc6f94c-e528-40ef-8d36-983bcd5aee34" />

### Lessons
- Scripted lessons covering vocabulary, grammar, reading, listening, speaking (role-play) and writing
- Every tutor message can be read aloud at normal or slow speed, and translated into the learner's native language
- Reading aloud with an intelligibility estimate from Whisper. Recordings are encrypted at rest (Fernet).
- Study sheets that can be saved for later review

<img width="1920" height="1080" alt="1" src="https://github.com/user-attachments/assets/5a94f32e-88c0-45be-8e19-008082a4f9cc" />
<img width="1920" height="1080" alt="2" src="https://github.com/user-attachments/assets/dc9436b6-7ab8-4d0a-9d18-502af5df44d9" />
<img width="1920" height="1080" alt="3" src="https://github.com/user-attachments/assets/eb6fb682-c094-4522-97ed-cb7b6579c859" />
<img width="1920" height="1080" alt="4" src="https://github.com/user-attachments/assets/68ec9459-587e-40b1-b722-0dc1753ebdee" />
<img width="1920" height="1080" alt="5" src="https://github.com/user-attachments/assets/c3cc001a-4887-466b-9c0b-b0252c423f19" />

### Assessments
- **Unit progress checks** (Listening, Reading & Use of English, Writing, Speaking)
- **Level exams** (A1 to C2) with a speaking part led by an AI examiner
- Integrity guards: mandatory fullscreen, tab and second-screen detection, blocked shortcuts and text selection. Answer keys are stripped server-side before an exercise reaches the browser, and cooldowns between attempts are enforced by the server.

<img width="1920" height="1080" alt="6" src="https://github.com/user-attachments/assets/260609a7-8a4c-44db-b672-74174bcccef3" />
<img width="1920" height="1080" alt="7" src="https://github.com/user-attachments/assets/cb0da2a8-4884-4738-a030-53b2efd0dbf0" />
<img width="1920" height="1080" alt="6" src="https://github.com/user-attachments/assets/0b70e512-fe2f-4f18-a84b-a5601621d6a8" />

### Practice and progress
- Suggested exercises based on the learner's recent mistakes
- Word of the day with a conversation about it
- Moderation of offensive language before any message reaches the model, with temporary blocks for repeat offences
- Saved material, profile metrics (words, day streak, study time, average accuracy) and milestones

<img width="1920" height="1080" alt="7" src="https://github.com/user-attachments/assets/ce982f2d-e355-4b20-8e39-dfc4cca057f5" />
<img width="1920" height="1080" alt="8" src="https://github.com/user-attachments/assets/e1f4a578-a56f-47bd-b6b4-f9bc529c1ee5" />

### Back office
- Customised Django admin with a separate staff sign-in
- Analytics dashboard (active learners, onboarding funnel, study, lessons, practice, exams, drop-offs, placement engine validation)
- Feature flags and a log of access attempts

<img width="1920" height="1080" alt="9" src="https://github.com/user-attachments/assets/751d74db-7316-4f8f-b65f-213fea09eea8" />
<img width="1920" height="1080" alt="10" src="https://github.com/user-attachments/assets/1d38bf5b-5c7e-4c76-8d9b-2fbade825e5f" />

## Tech stack

| Tier | Technologies |
|---|---|
| **Client** | React 19, TypeScript 6, Vite 8, React Compiler, Tailwind CSS 4, React Router 7, Motion, react-markdown, vite-plugin-pwa, hCaptcha |
| **Server (API)** | Python 3.14, Django 6.1, Django REST Framework 3.18, SimpleJWT, django-cors-headers, django-axes, argon2-cffi, cryptography (Fernet), qrcode |
| **Data** | PostgreSQL 18, psycopg 3, dj-database-url |
| **Local AI** | Ollama with `llama3.1:8b-instruct-q4_K_M` (8192-token context, about 6 GB of VRAM), openai-whisper (`base` model), piper-tts (8 voices: 4 British, 4 American), Argos Translate |
| **Deployment** | Gunicorn, WhiteNoise, Nginx (media delivery via X-Accel-Redirect) |
| **External services** | Resend (transactional email), hCaptcha, Merriam-Webster Dictionary API, Free Dictionary API. None of them is an AI service. |
| **Quality** | pytest, Vitest, ESLint, flake8, and a custom mutation-testing tool |

## Architecture

The system is split into four physical tiers: the client (React SPA/PWA), the application server (Django REST API), the database (PostgreSQL) and the local inference tier (Ollama, Whisper, Piper, Argos Translate).

The backend follows the [HackSoft Django Styleguide](https://github.com/HackSoftware/Django-Styleguide). Each layer is split by domain (account, ai, chat, curriculum, exam, lesson, placement, practice, progress_check, translation, tts, user):

| Layer | Responsibility |
|---|---|
| `views/` + `serializers/` | HTTP: validate input, call a service or selector, shape the JSON response |
| `services/` | Writes and business rules (cooldowns, moderation, step invariants) |
| `selectors/` | Reads only |
| `models/` | 30 models across 10 domain folders, using the Django ORM with no hand-written SQL |

Services return plain Python structures and never HTTP responses. That lets the 52 management commands reuse the same business logic without going through the API.

Authentication uses a 30-minute JWT access token sent in the `Authorization` header. The 7-day refresh token lives in an `httpOnly` cookie and is rotated and blacklisted. A custom authentication class also rejects tokens issued before a password change or a "sign out everywhere".

## Project structure

```
anglobot/
├── backend/
│   ├── config/
│   │   ├── django/          # settings per environment: base, local, production, test
│   │   └── settings/        # settings per concern: jwt, cors, axes, hcaptcha, email…
│   ├── api/
│   │   ├── models/          # persistence, by domain
│   │   ├── selectors/       # reads
│   │   ├── serializers/     # API input/output
│   │   ├── services/        # business rules (lesson engine, placement, exams, AI…)
│   │   ├── views/           # endpoints
│   │   ├── core/            # shared exceptions and encryption
│   │   ├── management/commands/   # content loading and maintenance
│   │   └── templates/analytics/   # admin analytics dashboard
│   └── tests/
├── frontend/
│   └── src/
│       ├── pages/           # screens mounted by the router
│       ├── components/      # UI by app area
│       ├── hooks/           # server requests and per-screen state
│       ├── context/         # auth and onboarding
│       ├── lib/             # API client (apiFetch), shared rules
│       ├── i18n/            # translations for the 5 languages
│       └── tests/
├── correr-testes.ps1        # runs backend tests and lint, frontend lint, build and tests
└── partir-e-provar.ps1      # mutation testing
```

Each folder has its own `README.md` describing what lives there.

## Testing

- **Backend:** pytest, with the test settings in `config/django/test.py`
- **Frontend:** Vitest (jsdom), with coverage via `npm run test:coverage`
- **Mutation testing ("Partir e provar"):** a custom tool that breaks production code on purpose, one mutation at a time. For each mutation it runs only the test that should catch it, then restores the file, to prove the test measures what it claims. The suite currently has 43 mutations across the backend and frontend.

`correr-testes.ps1` runs the five checks in parallel (backend tests, backend lint, frontend lint, build, frontend tests) and prints a summary.

## Running locally

**Requirements:** Python 3.14, Node.js, PostgreSQL 18, [Ollama](https://ollama.com), and ffmpeg (used by Whisper). The LLM needs about 6 GB of VRAM, so it fits on a dedicated 8 GB GPU.

```bash
# 1. Language model
ollama pull llama3.1:8b-instruct-q4_K_M

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # fill in the values
python manage.py makemigrations api                # migrations are not versioned
python manage.py migrate
python manage.py load_all                          # loads all content in the right order
python manage.py runserver

# 3. Frontend
cd ../frontend
cp .env.example .env
npm install
npm run dev
```

> The learning content (`backend/api/fixtures/`) is not included for copyright reasons (see [Learning content](#learning-content)), so `load_all` needs your own content in the same format. The Piper voice models are not included either.

## Learning content

For demonstration purposes and to ensure pedagogical validity, AngloBot's lessons and exercises use content adapted from Cambridge University Press & Assessment materials:
- the *Empower* and *American Empower* coursebooks and workbooks (A1 to C1)
- the Cambridge English authentic practice tests (A2 Key, B1 Preliminary, B2 First, C1 Advanced, C2 Proficiency)

Cambridge was chosen for its reputation in English language teaching and assessment. It also reflects a core design decision: AngloBot is half AI and half human validation. Lessons, exercises and exams are never generated by the model. They always come from materials written and validated by people. The AI is used to interact with the learner around that content: conversation, explanations, feedback on open answers, voice and translation.

Content was also adapted from *Upstream Proficiency C2* (Express Publishing). The vocabulary bank is built from the Oxford 3000 and Oxford 5000 word lists.

The level exams follow the format, part structure and cut-off points of the Cambridge English qualifications, but they use AngloBot's own scoring. They are not official Cambridge exams and do not use the Cambridge English Scale.

This is an academic, non-commercial project and is not affiliated with or endorsed by Cambridge University Press & Assessment, Express Publishing or Oxford University Press. All rights to the original materials belong to their owners. To respect those rights, the adapted content (`backend/api/fixtures/`) is not included in this repository: the app was developed and demonstrated with it, but only the source code is published here.

## Built with Llama

AngloBot uses Meta's **Llama 3.1**, run locally through Ollama. The model is not distributed with this project.

Llama 3.1 is licensed under the [Llama 3.1 Community License](https://llama.com/llama3_1/license), Copyright © Meta Platforms, Inc. All Rights Reserved.

## Author

**José Pedro Duarte Ramos**

Supervisor: Prof. Fernando Reinaldo da Silva Garcia Ribeiro · Co-supervisor: Prof. José Carlos Meireles Monteiro Metrolho
