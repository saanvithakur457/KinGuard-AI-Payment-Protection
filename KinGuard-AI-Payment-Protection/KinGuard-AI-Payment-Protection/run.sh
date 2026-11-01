#!/usr/bin/env bash
# One command setup + run (Mac / Linux). Usage: ./run.sh
set -e
cd "$(dirname "$0")"
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
echo ""
echo "KinGuard is starting at http://127.0.0.1:5000"
echo "  Simulated demo (no keys needed): http://127.0.0.1:5000/demo"
echo "  Add PayPal Sandbox + AI keys to .env, then restart, to see the real integrations."
echo ""
python app.py
