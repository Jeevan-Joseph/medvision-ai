#!/bin/bash
# MedVision AI — Local Setup Script
# Run once after cloning: bash scripts/setup.sh

set -e

echo "============================================"
echo "  MedVision AI — Environment Setup"
echo "============================================"

# 1. Create virtual environment
echo ""
echo "[1/7] Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
echo "[2/7] Installing Python dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "      ✓ Dependencies installed"

# 3. Copy .env if not exists
echo "[3/7] Setting up .env..."
if [ ! -f .env ]; then
    cp .env .env.backup 2>/dev/null || true
    echo "      ✓ .env file ready — edit DB_PASSWORD before continuing"
else
    echo "      ✓ .env already exists"
fi

# 4. Create MySQL database
echo "[4/7] Creating MySQL database..."
echo "      Run this SQL in MySQL:"
echo "      CREATE DATABASE medical_imaging_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
read -p "      Press Enter once done..."

# 5. Run migrations
echo "[5/7] Running migrations..."
python manage.py makemigrations accounts patients imaging diagnosis explainability
python manage.py migrate
echo "      ✓ Database migrated"

# 6. Create superuser
echo "[6/7] Creating admin user..."
python run_once/create_superuser.py

# 7. Collect static files
echo "[7/7] Collecting static files..."
python manage.py collectstatic --noinput -v 0
echo "      ✓ Static files collected"

echo ""
echo "============================================"
echo "  Setup complete!"
echo "  Run: source venv/bin/activate"
echo "  Then: python manage.py runserver"
echo "  URL: http://localhost:8000"
echo "============================================"
