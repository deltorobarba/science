"""Imports von code/security.ipynb; die Setup-Zelle lädt sie mit `from imports_security import *`.

Nur Bibliotheken, keine eigenen Funktionen: Die Agents der Teile 1 bis 4 werden im Notebook definiert und gepickelt.
Klassen und Module von hier nimmt cloudpickle als Verweis auf ihr Paket mit (google.adk, a2a, vertexai).
"""
import logging
import os
import subprocess
import uuid
import warnings
from importlib.metadata import version

import google.auth
import google.auth.transport.requests
import httpx
import vertexai
from a2a.server.context import ServerCallContext
from a2a.types import AgentCard, AgentSkill, Message, Part, Role, SendMessageRequest, TaskState
from google.adk.a2a.executor.a2a_agent_executor import A2aAgentExecutor
from google.adk.agents import LlmAgent
from google.adk.integrations.agent_registry import AgentRegistry
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.cloud import bigquery
from google.genai.errors import ClientError
from google.protobuf import json_format
from vertexai import types                       # types.IdentityType.AGENT_IDENTITY im Deploy
from vertexai.agent_engines import AdkApp
from vertexai.agent_engines.templates.a2a import A2aAgent, create_agent_card

warnings.filterwarnings("ignore")
