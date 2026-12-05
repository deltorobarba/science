"""Imports von code/mcp.ipynb; die Setup-Zelle lädt sie mit `from imports_mcp import *`.

Nur Bibliotheken, keine eigenen Funktionen: Der Agent wird im Notebook definiert und gepickelt.
Der Name beginnt mit imports_, weil code/gcp/ vorn auf sys.path steht: mcp.py würde das Paket mcp verdecken.
"""
import asyncio
import os
import warnings

# 1. Google Cloud Auth & Services
import google.auth
from google.auth.transport.requests import Request
from google.cloud import secretmanager
import vertexai

# 2. Google GenAI (Nachrichten-Typen)
from google.genai import types as genai_types

# 3. Google ADK (Agent, Runner & Sessions)
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService, VertexAiSessionService

# 4. MCP Tools & Connection Types
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

# 5. Agent Registry (MCP-Server im Katalog finden)
from google.adk.integrations.agent_registry import AgentRegistry

warnings.filterwarnings("ignore")
