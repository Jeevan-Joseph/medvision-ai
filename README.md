# MedVision AI — Multi-Modal Medical Imaging Diagnosis System

A Django web app that sends a medical image to a vision-language model and stores the answer as a structured draft report for a doctor to review.

By default it uses **Gemini 2.5 Flash**, called from a small FastAPI server that runs in a Kaggle notebook. A local **LLaVA** mode is also included as an option.

Both models are used as they are, with prompts. Nothing in this project was trained or fine-tuned, and there is no separate CNN classifier.

> **Learning project, not a medical device.** Accuracy has not been measured and nothing here is clinically validated. Do not use it for real patients or real patient data. See [Limitations](#limitations).

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 4.2 + Django REST Framework |
| Database | MySQL (8.0 in Docker Compose) |
| AI model (default) | Gemini 2.5 Flash through the `google-genai` SDK |
| AI server | FastAPI + Uvicorn in a Kaggle notebook, exposed with ngrok |
| AI model (optional, local) | LLaVA-NeXT (`llava-hf/llava-v1.6-mistral-7b-hf`), loaded in 4-bit NF4 on CUDA |
| Heatmap | OpenCV edge, brightness and texture overlay (not model attention) |
| Frontend | Django Templates + Bootstrap 5 |

Docker files are included but need fixes before they work. See [Setup (Docker)](#setup-docker).

---

## How It Works

```
Browser → Django → AI engine → JSON answer → cleaned up → saved in MySQL → doctor review
                      │
                      ├─ remote (USE_COLAB=True): FastAPI on Kaggle → Gemini 2.5 Flash
                      └─ local  (USE_COLAB=False): LLaVA on your own machine
```

- **Prompts:** each modality has its own prompt that asks for a JSON-only answer. Temperature is 0.1.
- **Retries (remote):** up to 5 attempts. It waits 60 seconds after a 429 (rate limit) error, and 10, 20, 30 then 40 seconds after 503 (overloaded) errors. Other errors are not retried.
- **JSON parsing (remote):** it removes markdown fences and tries a direct parse, then a parse from the first `{`, then a simple repair that drops the cut-off part and adds missing `}`.
- **If the answer still can't be parsed:** the raw text is saved as the findings, with low confidence, unknown severity and "Manual review required".
- **If the AI call itself fails:** a record titled "Analysis failed" is saved with the error message.
- **Clean-up before saving:** Django maps confidence and severity to a fixed set of values and makes sure the differential diagnoses are a list.

The settings are named `USE_COLAB` and `COLAB_API_URL`, but the notebook in this repo is written for Kaggle.

---

## Supported Modalities

| Modality | Value in code | Remote (Gemini) prompt | Local (LLaVA) prompt |
|---|---|---|---|
| X-ray, any body part | `chest_xray` | Radiologist prompt: chest, bone, spine, abdomen, skull, pelvis | Chest X-ray only |
| MRI, any body part | `brain_mri` | Radiologist prompt: brain, spine, joints, abdomen/pelvis | Brain MRI only |
| Skin lesion | `skin_lesion` | Dermatology prompt with ABCDE criteria | Dermatology prompt with ABCDE criteria |
| CT / PET-CT | `ct_scan` | CT prompt | None (falls back to the chest X-ray prompt) |
| Histopathology slide | `histopathology` | Pathology prompt for H&E slides | None (falls back to the chest X-ray prompt) |

These are the prompts that exist. They do not show how well the model performs on each type.

---

## Project Structure

```
medvision-ai/
├── config/               # Django settings, urls, wsgi
├── accounts/             # Custom User model with a role field, AuditLog, dashboard
├── patients/             # Patient registration and records
├── imaging/              # Medical image upload and management
├── diagnosis/            # AI engine, diagnosis records, review, REST API
│   └── llm_engine.py     # Remote (Gemini server) client + local LLaVA engine
├── explainability/       # OpenCV heatmap overlay
├── kaggle_notebook/      # FastAPI + Gemini server notebook
├── templates/            # Django HTML templates (Bootstrap 5)
├── static/               # CSS, JS
├── run_once/             # One-time setup scripts
├── scripts/              # Shell scripts
├── .env.example          # Copy this to .env
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

Not in the repo, created when you use the app: `.env`, `media/` (uploads and heatmaps), `models/` (LLaVA weights) and `staticfiles/`.

---

## Setup (Local)

You need Python 3.11 or 3.12 and a MySQL server.

### 1. Clone and create virtual environment

```bash
git clone https://github.com/Jeevan-Joseph/medvision-ai.git
cd medvision-ai

python3 -m venv venv
source venv/bin/activate          # Linux
# venv\Scripts\activate           # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cu121
pip install "numpy<2" djangorestframework django-cors-headers django-crispy-forms crispy-bootstrap5 mysqlclient
```

The second command is needed for now because `requirements.txt` leaves out these packages, and its NumPy version does not work with its OpenCV version. PyTorch is needed even in remote mode, because `llm_engine.py` imports it.

For local LLaVA mode, also install:

```bash
pip install bitsandbytes accelerate
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env`:

```
SECRET_KEY=your-50-char-secret-key
DB_NAME=medical_imaging_db
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost

# Remote mode (default in .env.example)
USE_COLAB=True
COLAB_API_URL=https://your-ngrok-url.ngrok-free.app
```

### 4. Create MySQL database

```sql
CREATE DATABASE medical_imaging_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create admin user

```bash
python run_once/create_superuser.py
```

### 7. Set up the AI model

**Option A: Gemini through Kaggle (default)**

1. Open [`kaggle_notebook/kaggle_medvision_server.ipynb`](kaggle_notebook/kaggle_medvision_server.ipynb) on Kaggle.
2. Add two Kaggle secrets: `GEMINI_API_KEY` and `NGROK_TOKEN`.
3. Turn Internet on. A GPU is not needed, because the model runs on Google's servers.
4. Run the cells.
5. Copy the ngrok address into `COLAB_API_URL` in `.env`. Use only the base address, **without** `/diagnose`, because Django adds that itself.

**Option B: LLaVA on your own machine**

```bash
python run_once/download_models.py
```

This downloads `llava-hf/llava-v1.6-mistral-7b-hf` (listed as ~14 GB in the script) to `models/llava_main/`. Then set this in `.env`:

```
USE_COLAB=False
LLM_MODEL_PATH=models/llava_main
LLM_DEVICE=auto
```

If you have no CUDA GPU, set `LLM_DEVICE=cpu`. `auto` does not fall back to CPU correctly yet.

### 8. Start the server

```bash
python manage.py runserver
```

Open: **http://localhost:8000**

---

## Setup (Docker)

The repo has a [`Dockerfile`](Dockerfile) and a [`docker-compose.yml`](docker-compose.yml) with MySQL, Redis and a Gunicorn web service. **They do not work as committed.** To fix them:

- Add the PyTorch `cu121` package index to the `pip install` step, or it cannot find `torch==2.5.1+cu121`.
- Add the missing packages from step 2 above, plus `gunicorn`, to `requirements.txt`.
- Set `DB_PASSWORD` in `.env` to match `MYSQL_ROOT_PASSWORD` in `docker-compose.yml`.

Redis starts, but the app does not use it yet. Celery has settings only, with no tasks, so a diagnosis runs inside the web request.

---

## Usage Flow

```
Register Patient
    ↓
Upload Medical Image (X-ray / MRI / CT / skin lesion / histopathology)
    ↓
Run AI Diagnosis  →  Gemini (or local LLaVA) answers with a structured report
    ↓
View Report       →  diagnosis + confidence + severity + reasoning
    ↓
Generate Heatmap  →  OpenCV overlay of edges, brightness and texture
    ↓
Doctor Review     →  accept / override AI diagnosis + notes
    ↓
Radiologist Annotation  →  agree / disagree / uncertain + written annotation
```

---

## About the Heatmap

The heatmap **does not show what the AI looked at**. It is made from the image alone with OpenCV, and the model's output is not used.

| Modality | What the overlay highlights |
|---|---|
| X-ray | Edges and local texture, with the outer border turned down |
| MRI | Edges, the brightest 15% of pixels, and local texture |
| Skin lesion | Edge strength, weighted towards the centre |
| CT, histopathology | Edges only |

A red area means strong edges, brightness or texture. It does not mean disease. The app's screens and some code names still say "attention", and that wording needs to be corrected.

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/diagnoses/` | List the latest 50 diagnoses |
| GET | `/api/diagnoses/<id>/` | Get single diagnosis |
| POST | `/api/diagnoses/run/<image_id>/` | Run AI diagnosis on an uploaded image |

All endpoints need a logged-in session (there is no token login). POST requests also need a CSRF token.

---

## User Roles

Users have one of three roles: Admin, Doctor or Radiologist.

**Roles are mostly labels at the moment.** Any logged-in user can register patients, upload images, run diagnoses, review and annotate. The Admin role adds a user count and recent audit logs to the dashboard, plus a menu link to Django admin. Opening Django admin needs a staff account, such as the one made in step 6.

---

## Limitations

**AI output**
- No accuracy, sensitivity or specificity has been measured. The repo has no test dataset or evaluation code.
- "Confidence" is a word the model writes about itself. It is not a calculated probability.
- The full answer is not checked against a schema. Severity clean-up uses simple text matching, so "abnormal" would be saved as "normal".
- The JSON repair does not handle an answer cut off inside a list. That goes to the manual review fallback.
- The heatmap does not explain the model's decision.

**Images**
- DICOM files are rejected, although the upload page lists them. Only image formats that Pillow can open work.
- Each diagnosis uses one 2D image, not a full CT or MRI series. Clinical notes and patient history are not sent to the model.
- The notebook labels every image as JPEG when calling Gemini, even if it is a PNG.

**Privacy and security**
- In remote mode, images go through ngrok and Kaggle to Google's Gemini API. The app does not anonymise them.
- The notebook's `/diagnose` endpoint has no login or API key, so anyone with the address can use it while it is running.
- Anyone can register and choose any role, and role permissions are not enforced.
- The audit log is partial. For example, annotations, patient edits and diagnoses run through the API are not logged.

**Reliability**
- The web request waits until the AI answers, including retries, which can take minutes.
- When the AI call fails, the image is still marked "done", so the page does not offer a retry.
- There are no automated tests yet.

---

## Key Files Reference

| File | Purpose |
|---|---|
| [`diagnosis/llm_engine.py`](diagnosis/llm_engine.py) | Remote client, local LLaVA engine and local prompts |
| [`kaggle_notebook/kaggle_medvision_server.ipynb`](kaggle_notebook/kaggle_medvision_server.ipynb) | FastAPI server, Gemini call, retries, JSON parsing and remote prompts |
| [`diagnosis/views.py`](diagnosis/views.py) | Diagnosis flow, clean-up of AI output, doctor review |
| [`explainability/attention.py`](explainability/attention.py) | OpenCV heatmap overlay |
| [`accounts/models.py`](accounts/models.py) | Custom User with roles + AuditLog |
| [`diagnosis/models.py`](diagnosis/models.py) | Diagnosis, ModelVersion, RadiologistAnnotation |
| [`config/settings.py`](config/settings.py) | Django configuration |
| [`.env.example`](.env.example) | Template for secret keys, DB login and AI mode |

---

## Common Commands

```bash
# Apply migrations
python manage.py migrate

# Start dev server
python manage.py runserver

# Django shell
python manage.py shell

# Create superuser interactively
python manage.py createsuperuser

# Check for issues
python manage.py check
```
