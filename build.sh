#!/usr/bin/env bash
# Exit on error
set -o errexit

# Install dependencies
pip install -r requirements.txt

# Run Backend
uvicorn backend.app.main:app --host 0.0.0.0 --port 10000