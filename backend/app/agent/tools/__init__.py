"""Herramientas del agente: las únicas acciones que el LLM puede solicitar.

- `base`: contrato (`Tool`, `DestructiveTool`) y servicios que reciben.
- `orders`, `tickets`: una herramienta por clase, agrupadas por dominio.
- `registry`: la lista de herramientas que ve el modelo.
- `toolbox`: valida, comprueba y ejecuta lo que pide el modelo.
"""

from app.agent.tools.base import DestructiveTool, NoArgs, Tool, ToolServices
from app.agent.tools.registry import TOOLS
from app.agent.tools.toolbox import InvalidToolCall, ToolBox, ValidatedCall

__all__ = [
    "TOOLS",
    "DestructiveTool",
    "InvalidToolCall",
    "NoArgs",
    "Tool",
    "ToolBox",
    "ToolServices",
    "ValidatedCall",
]
