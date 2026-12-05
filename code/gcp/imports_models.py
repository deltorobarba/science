"""Imports von code/models.ipynb; die Setup-Zelle lädt sie mit `from imports_models import *`.

Der Name beginnt mit imports_, weil code/gcp/ vorn auf sys.path steht: models.py könnte ein gleichnamiges Paket
verdecken.
"""
import os
import warnings

# 1. Google Cloud Auth & Vertex AI
import google.auth
import google.auth.transport.requests
import vertexai
from vertexai import model_garden

# 2. Google GenAI SDK
from google import genai
from google.genai import types

# 3. OpenAI SDK (für den OpenAI-kompatiblen Endpunkt von Vertex AI)
from openai import OpenAI

# 4. LiteLLM
import litellm

warnings.filterwarnings("ignore")
