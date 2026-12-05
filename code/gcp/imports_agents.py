"""Imports von code/agents.ipynb; die Setup-Zelle lädt sie mit `from imports_agents import *`.

Nur Bibliotheken, keine eigenen Funktionen: Die Agents werden im Notebook definiert und gepickelt. Klassen und Module
von hier nimmt cloudpickle als Verweis auf ihr Paket mit (google.adk, vertexai), nicht auf diese Datei.
Der Name beginnt mit imports_, weil code/gcp/ vorn auf sys.path steht: agents.py würde das Paket agents verdecken.
"""
import logging
import os
import re
import warnings
from importlib.metadata import version

import vertexai
from google.adk.agents import LlmAgent
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.adk.tools import VertexAiSearchTool, google_search, load_memory, url_context
from google.adk.workflow import JoinNode, RetryConfig, Workflow, node     # ADK 2.13 Workflow API
from google.genai import types
from vertexai.preview import reasoning_engines

warnings.filterwarnings("ignore")
