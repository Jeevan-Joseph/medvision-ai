# MedVision AI — Multi-Modal Medical Imaging Diagnosis System

LLM-only medical imaging platform powered by **LLaVA** (Vision Language Model).  
No CNN classifiers. Pure vision-language AI for diagnosis.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Django 4.2 + Django REST Framework |
| Database | MySQL 8.0 |
| AI Model | LLaVA-1.5-7B (HuggingFace) |
| Explainability | VLM Attention Maps |
| Frontend | Django Templates + Bootstrap 5 |
| Task Queue | Celery + Redis (optional) |
| Deploy | Docker + Gunicorn + Nginx |

---

## Supported Modalities

| Modality | Model Prompt Strategy |
|---|---|
| Chest X-Ray | Expert radiologist prompt with lung/heart analysis |
| Brain MRI | Neuroradiology prompt with tumor/edema detection |
| Skin Lesion | Dermatology + ABCDE criteria prompt |

---

## Project Structure

```
medical_imaging_system/
├── config/               # Django settings, urls, wsgi
├── accounts/             # Custom User model, RBAC (Admin/Doctor/Radiologist), AuditLog
├── patients/             # Patient registration and records
├── imaging/              # Medical image upload and management
├── diagnosis/            # LLM inference engine, diagnosis CRUD, REST API
│   └── llm_engine.py     # Core LLaVA inference engine (singleton)
├── explainability/       # VLM attention heatmap generation
├── templates/            # Django HTML templates (Bootstrap 5)
├── static/               # CSS, JS
├── media/                # Uploaded images, generated heatmaps
├── models/               # Downloaded HuggingFace model weights
├── run_once/             # One-time setup scripts
├── scripts/              # Shell scripts for setup and dev server
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env
```

---

## Setup (Local)

### 1. Clone and create virtual environment

```bash
git clone <your-repo-url>
cd medical_imaging_system

python3 -m venv venv
source venv/bin/activate          # Linux/Mac
# venv\Scripts\activate           # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

For GPU support (CUDA 11.8):
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### 3. Configure environment

```bash
cp .env .env.bak   # backup
nano .env          # edit DB_PASSWORD and SECRET_KEY
```

Required `.env` values:
```
SECRET_KEY=your-50-char-secret-key
DB_NAME=medical_imaging_db
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_HOST=localhost
LLM_MODEL_PATH=models/llava_main
LLM_DEVICE=auto
```

### 4. Create MySQL database

```sql
mysql -u root -p
CREATE DATABASE medical_imaging_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;
```

### 5. Run migrations

```bash
python manage.py makemigrations accounts patients imaging diagnosis explainability
python manage.py migrate
```

### 6. Create admin user

```bash
python run_once/create_superuser.py
```

### 7. Collect static files

```bash
python manage.py collectstatic --noinput
```

### 8. Download AI models from HuggingFace

```bash
# Login to HuggingFace first (required for some models)
huggingface-cli login

# Download models
python run_once/download_models.py
```

This downloads `llava-hf/llava-v1.6-mistral-7b-hf` (~14GB) to `models/llava_main/`.

### 9. Start the server

```bash
python manage.py runserver
# or
bash scripts/run.sh
```

Open: **http://localhost:8000**

---

## Setup (Docker)

```bash
# Build and start all services
docker-compose up --build

# Run migrations (first time only)
docker-compose exec web python manage.py migrate

# Create admin user (first time only)
docker-compose exec web python run_once/create_superuser.py
```

Note: You still need to download models to `models/llava_main/` on your host machine before building the Docker image.

---

## Usage Flow

```
Register Patient
    ↓
Upload Medical Image (chest_xray / brain_mri / skin_lesion)
    ↓
Run AI Diagnosis  →  LLaVA analyzes image with expert prompt
    ↓
View Report       →  diagnosis + confidence + severity + reasoning
    ↓
Generate Heatmap  →  VLM attention overlay on original image
    ↓
Doctor Review     →  accept / override AI diagnosis + notes
    ↓
Radiologist Annotation  →  agree/disagree + written annotation
```

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/diagnoses/` | List all diagnoses |
| GET | `/api/diagnoses/<id>/` | Get single diagnosis |
| POST | `/api/diagnoses/run/<image_id>/` | Run AI diagnosis on image |

---

## Hardware Requirements

| Setup | RAM | VRAM | Speed |
|---|---|---|---|
| CPU only | 16 GB | — | ~3 min/image |
| GPU (4-bit quant) | 16 GB | 8 GB | ~15 sec/image |
| GPU (full fp16) | 32 GB | 16 GB | ~5 sec/image |

The engine uses `load_in_4bit=True` automatically on CUDA to minimise VRAM usage.

---

## User Roles

| Role | Permissions |
|---|---|
| Admin | Full access + user management + audit logs |
| Doctor | Register patients, view diagnoses, write reviews |
| Radiologist | Upload images, run diagnosis, add annotations |

---

## Key Files Reference

| File | Purpose |
|---|---|
| `diagnosis/llm_engine.py` | Core LLaVA inference engine + modality prompts |
| `explainability/attention.py` | VLM attention heatmap generator |
| `accounts/models.py` | Custom User with roles + AuditLog |
| `diagnosis/models.py` | Diagnosis, ModelVersion, RadiologistAnnotation |
| `config/settings.py` | All Django configuration |
| `.env` | Secret keys and DB credentials |

---

## Common Commands

```bash
# Make and apply migrations
python manage.py makemigrations
python manage.py migrate

# Start dev server
python manage.py runserver

# Django shell
python manage.py shell

# Run tests
python manage.py test

# Create superuser interactively
python manage.py createsuperuser

# Check for issues
python manage.py check
```
