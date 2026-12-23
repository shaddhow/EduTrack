# EduTrack

![Python](https://img.shields.io/badge/python-3.12-blue)
![Architecture](https://img.shields.io/badge/mode-100%25%20offline--first-brightgreen)
![Database](https://img.shields.io/badge/database-SQLite-003B57)
![License](https://img.shields.io/badge/license-not%20specified-lightgrey)

**An offline-first desktop companion for BUBT student record management, CGPA forecasting, AI academic advising, and transcript reporting.**

---

## Project Overview

EduTrack is a Python desktop application built with **PyWebView** (Microsoft Edge WebView2) and a local **SQLite** database (`edutrack.db`). It bundles its HTML, CSS, local fonts (Inter & JetBrains Mono), and Chart.js into a single desktop interface connected directly to local Python services through `desktop_bridge.py`. A legacy Tkinter interface is also available via `--legacy`.

All core features—including grading, ML prediction, academic advising, BUBT NX text/CSV import, and PDF report generation—work offline on the local machine.

---

## Key Features

### Student Workspace
- **Dashboard:** Overview of academic standing, CGPA summary, credits, and weekly schedule preview.
- **Trajectory & Forecasting:** Required GPA back-calculator to reach a target CGPA and ML-based final mark/grade & academic risk prediction (`modules/predictor.py`, `modules/offline_ml.py`).
- **CGPA & Retake Tools:** Official BUBT grading scale (`A+` to `F`, plus non-graded `I`/`W`), credit-weighted CGPA calculation with retake/improvement deduplication (keeps highest earned grade point), and semester GPA calculator (`modules/grading.py`).
- **100-Marks Breakdown:** Tracks BUBT's `30` (Midterm) + `30` (Continuous Assessment) + `40` (Final) split and calculates the final exam marks required to hit a target grade.
- **AI Academic Advisor (Offline):** Supports English and Banglish queries using a layered offline pipeline (`modules/ai_advisor.py`):
  1. Embedded local GGUF LLM via `bin/llama-cli.exe` (prefers `qwen2.5-3b-instruct-q4_k_m.gguf`, falls back to `llama-3.2-1b-instruct-q4_k_m.gguf`).
  2. Local Ollama server on `localhost:11434` (if running).
  3. Built-in `BUBTAcademicBrain` (TF-IDF + cosine similarity over `data/bubt_knowledge_base.json`) and deterministic offline coaching rules.
- **Analytics & Optimal Grade Plan:** Visual charts (Chart.js) and grade planning toward target CGPA.
- **Attendance & Routine Management:** Track class attendance per course, manage weekly routines (day, time, room, building, intake, section, faculty initial), and audit attendance clearance.
- **BUBT NX Importer:** Parse and import copy-pasted BUBT NX portal rows or tab/CSV grade records into SQLite with automatic retake detection (`modules/bubt_importer.py`).
- **PDF Reports:** Export official-style PDF transcripts and attendance clearance reports via ReportLab (`modules/pdf_generator.py`).
- **Settings & Data Backup:** Profile, department credit defaults (`CSE`, `EEE`, `BBA`, `English`, `Law`, `Textile`, `Civil`, `Economics`, `Architecture`), academic goals, accent themes, password change, and atomic JSON backup export/restore.

### Faculty Workspace
- **Faculty Dashboard & Section View:** Manage assigned sections and update student grades.

> [!IMPORTANT]
> EduTrack uses PBKDF2-HMAC-SHA256 password hashing locally, but ships with seeded demo accounts intended for development and evaluation only. Change or remove demo credentials before using real student data.

---

## Tech Stack

| Component | Technology |
| --- | --- |
| Language | Python 3.12 (project target) |
| Desktop UI | PyWebView (`>=6.0.0`) with bundled HTML/CSS/JS, Chart.js, local WOFF2 fonts |
| Legacy UI | Tkinter / CustomTkinter (`>=6.0.0`) |
| Database | SQLite (built into Python standard library) |
| PDF Generation | ReportLab (`>=4.0.0`) |
| Charts & Imaging | Chart.js (embedded), Matplotlib (`>=3.8.0`), Pillow (`>=10.0.0`) |
| Offline ML & Brain | scikit-learn (`>=1.4.0`), NumPy (`>=1.26.0`), Joblib |
| Offline Generative LLM *(Optional)* | `llama.cpp` (`llama-cli.exe`) with Qwen 2.5 3B / Llama 3.2 1B GGUF, or local Ollama |
| Testing | `unittest` (`run_tests.py`), `pytest` (`>=8.0.0`) |
| Packaging *(Windows)* | PyInstaller (`build_exe.bat`) |

---

## Setup & Installation

### Prerequisites
- Python **3.12** recommended
- Git
- Windows with Microsoft Edge WebView2 Runtime (pre-installed on modern Windows 10/11)

### 1. Clone the repository

```bash
git clone https://github.com/shaddhow/EduTrack.git
cd EduTrack
```

### 2. Create and activate a virtual environment

**Windows PowerShell**
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script activation, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*

**Windows Command Prompt**
```bat
py -3.12 -m venv .venv
.venv\Scripts\activate.bat
```

**macOS / Linux**
```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Environment configuration *(Optional)*

```bash
cp .env.example .env
```

- `EDUTRACK_DB_PATH` — Override the default database location (`./edutrack.db`).
- `GEMINI_API_KEY` — Kept in `.env.example` and the database schema for compatibility, though the current AI Advisor (`modules/ai_advisor.py`) runs 100% offline.

### 5. Optional: Offline LLM & ML Model Setup

- **Pre-trained ML model:** `database/academic_ml_model.joblib` is already included in the repository. To retrain the Deep MLP regressor/classifier model:
  ```bash
  python train_model.py
  ```
- **Embedded GGUF LLM *(optional)*:** To enable local generative advising with `llama-cli.exe`, place `llama-cli.exe` in `bin/` and a GGUF model in `models/`. You can download a model with:
  ```bash
  python download_model.py --model qwen   # Qwen 2.5 3B Instruct (default)
  python download_model.py --model llama  # Llama 3.2 1B Instruct (lightweight)
  ```
  *(Note: `download_model.py` currently targets `d:/EduTrack/models/` as its destination path; move the file to `<project-root>/models/` if your repo is located elsewhere.)*

---

## How to Run

### Standard Desktop App (PyWebView)
```bash
python main.py
```
On Windows, you can also double-click **`run_edutrack.bat`**, which automatically uses `.venv\Scripts\python.exe` if present.

### Legacy Tkinter Interface
```bash
python main.py --legacy
```

### Run Tests
- Built-in test runner (runs 4 core test modules without external frameworks):
  ```bash
  python run_tests.py
  ```
- Full test suite (runs all 6 test files in `tests/`):
  ```bash
  pytest
  ```

### Build Standalone Windows Executable
```bat
build_exe.bat
```
Builds `dist\EduTrack.exe` using PyInstaller with `EduTrack.manifest` (Per-Monitor DPI awareness) and the bundled `assets/`, `web_ui/`, `data/`, `database/`, and `edutrack.db`.

---

## Demo Accounts

The database initializes automatically on first launch (`database/db_config.py`) with the following seeded demo accounts (all share the same demo password):

| Role | User ID | Password |
| --- | --- | --- |
| Student | `20255103311` | `EduTrack2026!` |
| Faculty | `FACULTY001` | `EduTrack2026!` |
| Faculty | `FAC-2026-CSE` | `EduTrack2026!` |

---

## Project Structure

```text
EduTrack/
├── assets/                     # App icons (.ico, .png)
├── data/                       # BUBT knowledge base JSON & training dataset JSONL
├── database/
│   ├── academic_ml_model.joblib # Pre-trained offline ML model bundle
│   ├── db_config.py            # SQLite initialization, migrations, PBKDF2 auth & demo seed
│   └── schema.sql              # Database schema (users, students, courses, enrollments, etc.)
├── modules/
│   ├── academic_brain.py       # TF-IDF/cosine similarity BUBT domain reasoning engine
│   ├── ai_advisor.py           # Offline LLM / Ollama / expert-rule advisor
│   ├── app_icon.py             # Application icon helper
│   ├── bubt_importer.py        # BUBT NX copy-paste & CSV/TSV grade importer
│   ├── crud.py                 # Database CRUD & JSON backup/restore operations
│   ├── grading.py              # BUBT grading scale, retake-aware CGPA & 30+30+40 math
│   ├── offline_llm.py          # Embedded llama-cli.exe GGUF runner
│   ├── offline_ml.py           # Offline ML prediction & risk classification pipeline
│   ├── pdf_generator.py        # ReportLab transcript & clearance PDF generator
│   ├── predictor.py            # Target CGPA trajectory engine
│   └── typography.py           # Font/typography utilities
├── scripts/
│   └── generate_progress_report.py
├── tests/                      # Unit tests (6 test modules)
├── UI/
│   └── main_window.py          # Legacy Tkinter interface (--legacy)
├── web_ui/
│   ├── assets/                 # Chart.js & offline WOFF2 fonts (Inter, JetBrains Mono)
│   ├── app.js                  # Frontend controller
│   ├── index.html              # Desktop UI template (Student & Faculty workspaces)
│   └── styles.css              # Styling
├── .env.example                # Optional environment variable template
├── auth_ui.py                  # Compatibility launcher for desktop_app.py
├── build_exe.bat               # PyInstaller Windows build script
├── CONTRIBUTING.md             # Contribution & branching guidelines
├── desktop_app.py              # PyWebView window setup, High-DPI & HTML bundling
├── desktop_bridge.py           # Python JS API bridge exposed to WebView2
├── download_model.py           # Optional GGUF model downloader
├── EduTrack.manifest           # Windows DPI awareness manifest
├── generate_report.py          # Progress report PDF generator script
├── main.py                     # Application entry point
├── requirements.txt            # Python dependencies
├── run_edutrack.bat            # Windows launcher script
├── run_tests.py                # Standalone unittest runner
└── train_model.py              # Deep MLP training pipeline
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for branching conventions, commit message style, and pull request guidelines.

## License

No license file is currently specified in this repository. Add a `LICENSE` file before redistributing.
