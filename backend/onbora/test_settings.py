"""Offline test database; never connect to the configured application database."""
import os
import tempfile
import uuid
from .settings import *  # noqa: F403

DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}
GEMINI_API_KEY = ""
ONBORA_AI_PROVIDER = "fake"
ONBORA_RESEARCH_API_TOKEN = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["ONBORA_AI_PROVIDER"] = "fake"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
ONBORA_DOSSIER_WITHDRAWAL_LEDGER = os.path.join(tempfile.gettempdir(), 'onbora-test-' + uuid.uuid4().hex + '.jsonl')
ONBORA_DOSSIER_REQUIRE_LEDGER = False
ONBORA_RESEARCH_ACQUISITION_ENABLED = False
