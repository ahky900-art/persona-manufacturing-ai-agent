"""Temporary Render entrypoint compatibility.
The existing Render service still starts api.kosha_service:app; the service now exposes
career research endpoints only. No KOSHA or industrial-safety routes remain.
"""
from api.career_service import app
