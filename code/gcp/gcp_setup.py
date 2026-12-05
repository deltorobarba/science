"""Gemeinsamer Anfang der Job-Notebooks zu Google Cloud (agents, models, mcp, security).

installs(notebook)  installiert in Colab die festen Versionen eines Notebooks; lokal prüft es sie nur.
connect(...)        setzt die Umgebungsvariablen für Vertex AI und gibt den vertexai.Client zurück.
Die Imports je Notebook stehen daneben in imports_<notebook>.py.

Hier steht nichts, was ein deployter Agent braucht. Agents und Tools werden im Notebook definiert und dort
gepickelt; in der Cloud gibt es dieses Modul nicht.
"""
import importlib.metadata
import logging
import os
import subprocess
import sys
import warnings

PROJECT_ID = "deltorobarba"
PROJECT_NUMBER = "622694106880"
LOCATION = "us-central1"                          # Region von Agent Runtime, Cloud Run und Agent Gateway
STAGING_BUCKET = "gs://deltorobarba-agent-staging"

# Feste Versionen statt --upgrade: Der Deploy pinnt dieselben Versionen, damit das Pickle in der Cloud passt
_ADK = {
    "google-cloud-aiplatform[agent_engines,adk]": "2.6.0",
    "google-adk":                                 "2.13.0",
    "google-genai":                               "2.33.0",
}
PAKETE = {
    "agents":   _ADK,
    "models":   {"google-genai": "2.33.0", "google-cloud-aiplatform": "2.6.0", "openai": "2.54.0",
                 "litellm": "1.106.4"},
    "mcp":      {"google-cloud-aiplatform[agent_engines,adk]": "2.6.0", "google-adk": "2.13.0", "mcp": "1.30.0",
                 "google-cloud-secret-manager": "2.30.0"},
    "security": {**_ADK, "a2a-sdk[http-server]": "1.1.2"},   # A2A braucht das SDK mit dem Server-Teil
}


def installs(notebook: str) -> None:
    """In Colab die festen Versionen installieren; lokal nur prüfen (pip würde sonst die conda-Umgebung ändern)."""
    pakete = PAKETE[notebook]
    if "google.colab" in sys.modules:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *[f"{p}=={v}" for p, v in pakete.items()]],
                       check=True)
    fehlend = []
    for paket, soll in pakete.items():
        name = paket.split("[")[0]
        try:
            ist = importlib.metadata.version(name)
            print(f"{name}: {ist}" + ("" if ist == soll else f"  (erwartet {soll})"))
        except importlib.metadata.PackageNotFoundError:
            fehlend.append(name)
    if fehlend:
        raise ImportError(f"Es fehlt: {', '.join(fehlend)}. Lokal bitte selbst installieren und vorher mit "
                          "pip install --dry-run prüfen, was pip sonst noch ändern würde.")


def connect(model_location: str = "global", api_version: str | None = None):
    """Vertex AI über Application Default Credentials (ADC) einrichten und den Client zurückgeben.

    model_location: Wo die Modelle laufen; landet in GOOGLE_CLOUD_LOCATION. Gemini 3.x und Gemini 4 gibt es nicht
        regional, nur auf 'global' (Gemini 4 auch 'us' und 'eu').
    api_version: "v1beta1" für identity_type, agent_gateway_config und den A2A-Endpunkt von Agent Runtime.
    """
    import vertexai

    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "1"           # google-genai spricht Vertex AI statt der Gemini API
    os.environ["GOOGLE_CLOUD_PROJECT"] = PROJECT_ID
    os.environ["GOOGLE_CLOUD_LOCATION"] = model_location
    os.environ["VERTEXAI_PROJECT"] = PROJECT_ID             # LiteLLM für Partner- und offene Modelle
    os.environ["VERTEXAI_LOCATION"] = LOCATION
    os.environ["CLOUDSDK_CORE_INTERACTIVE_UX_STYLE"] = "OFF"  # gcloud ohne Spinner, Jupyter zeichnet ihn falsch

    # Fortschritt von Deploys zeigen: Das SDK loggt LRO und Resource-Namen auf INFO, was Jupyter sonst verschluckt
    log = logging.getLogger("vertexai_genai.agentengines")
    log.setLevel(logging.INFO)
    log.propagate = False
    if not log.handlers:
        log.addHandler(logging.StreamHandler())

    vertexai.init(project=PROJECT_ID, location=LOCATION)    # A2aAgent liest Projekt und Region von hier
    with warnings.catch_warnings():                         # vertexai.Client meldet, dass es agentplatform.Client
        warnings.simplefilter("ignore", FutureWarning)      # gibt; die Notebooks bleiben vorerst bei vertexai
        client = vertexai.Client(project=PROJECT_ID, location=LOCATION,
                                 http_options=dict(api_version=api_version) if api_version else None)
    print(f"✅ Vertex AI über ADC: Projekt {PROJECT_ID}, Region {LOCATION}, Modelle auf '{model_location}'"
          + (f", API {api_version}" if api_version else ""))
    return client
