"""Entry point.

Production:  gunicorn wsgi:app
Development: flask --app wsgi run --debug --port 8000
"""
from app import create_app

app = create_app()
