#!/bin/bash
# Start the MedVision AI development server

set -e

# Activate venv if not already active
if [ -z "$VIRTUAL_ENV" ]; then
    source venv/bin/activate
fi

echo "Starting MedVision AI..."
echo "URL: http://localhost:8000"
echo "Press Ctrl+C to stop"
echo ""

python manage.py runserver 0.0.0.0:8000
