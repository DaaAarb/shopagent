"""Validación, comprobación previa y ejecución de lo que pide el modelo.

El modelo propone herramienta y argumentos; aquí se validan con Pydantic y se
ejecutan a través de la capa de servicios. Los errores de negocio vuelven al
modelo como resultado, para que se los explique al cliente.
"""

from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from app.agent.llm import ToolCall, ToolResult, ToolSpec
from app.agent.tools.base import DestructiveTool, Tool, ToolServices
from app.agent.tools.registry import TOOLS
from app.services import ShopError


class InvalidToolCall(Exception):
    """Herramienta inexistente o argumentos inválidos; el mensaje vuelve al modelo."""


@dataclass(frozen=True)
class ValidatedCall:
    tool: Tool
    args: BaseModel

    @property
    def is_destructive(self) -> bool:
        return isinstance(self.tool, DestructiveTool)

    def confirmation_text(self) -> str:
        assert isinstance(self.tool, DestructiveTool), "Solo las destructivas se confirman"
        return self.tool.confirmation(self.args)


class ToolBox:
    def __init__(self, services: ToolServices) -> None:
        self.services = services

    def specs(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name=t.name, description=t.description, parameters=t.args_model.model_json_schema()
            )
            for t in TOOLS.values()
        ]

    def validate(self, call: ToolCall) -> ValidatedCall:
        tool = TOOLS.get(call.name)
        if tool is None:
            raise InvalidToolCall(f"La herramienta '{call.name}' no existe.")
        try:
            args = tool.args_model.model_validate(call.arguments)
        except ValidationError as exc:
            problems = "; ".join(
                f"{'.'.join(map(str, e['loc'])) or 'argumentos'}: {e['msg']}" for e in exc.errors()
            )
            raise InvalidToolCall(f"Argumentos inválidos para '{call.name}': {problems}") from exc
        return ValidatedCall(tool=tool, args=args)

    def precheck(self, user_id: int, call: ValidatedCall) -> ToolResult | None:
        """None si la acción es posible; si no, el error como resultado para el modelo."""
        if not isinstance(call.tool, DestructiveTool):
            return None
        try:
            call.tool.precheck(self.services, user_id, call.args)
        except ShopError as exc:
            return ToolResult(name=call.tool.name, content={"error": str(exc)})
        return None

    def run(self, user_id: int, call: ValidatedCall) -> ToolResult:
        """Ejecuta la herramienta; los errores de negocio se devuelven como resultado para el modelo."""
        try:
            content = call.tool.run(self.services, user_id, call.args)
        except ShopError as exc:
            content = {"error": str(exc)}
        return ToolResult(name=call.tool.name, content=content)
