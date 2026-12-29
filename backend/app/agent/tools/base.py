"""Contrato de las herramientas (patrón Command).

Cada herramienta es una subclase de `Tool` con su nombre, su descripción para el
modelo y el modelo Pydantic de sus argumentos. Las que heredan de `DestructiveTool`
modifican datos y requieren comprobación previa y aprobación del cliente.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, ClassVar

from pydantic import BaseModel

from app.services import OrderService, TicketService


@dataclass(frozen=True)
class ToolServices:
    """Servicios que usan las herramientas: nunca acceden a la BD directamente."""

    orders: OrderService
    tickets: TicketService


# Para herramientas sin argumentos. Sin docstring a propósito: Pydantic lo
# convertiría en `description` del JSON Schema y le llegaría al modelo.
class NoArgs(BaseModel):
    pass


class Tool(ABC):
    """Una acción que el modelo puede pedir.

    Los métodos reciben el `user_id` de la sesión, nunca uno propuesto por el modelo:
    ni un prompt injection permite actuar como otro usuario.
    """

    name: ClassVar[str]
    # Las `description` (de la herramienta y de los campos) llegan al modelo.
    description: ClassVar[str]
    args_model: ClassVar[type[BaseModel]]

    @abstractmethod
    def run(self, s: ToolServices, user_id: int, args: Any) -> dict[str, Any]: ...


class DestructiveTool(Tool):
    """Modifica datos: el backend pide confirmación antes de ejecutarla.

    `precheck` y `confirmation` son abstractos: Python no deja instanciar una
    destructiva que no los implemente.
    """

    @abstractmethod
    def precheck(self, s: ToolServices, user_id: int, args: Any) -> None:
        """Solo lectura; lanza ShopError si la acción es imposible ahora mismo."""

    @abstractmethod
    def confirmation(self, args: Any) -> str:
        """Texto de la pregunta de confirmación (lo genera el backend, no el LLM)."""


def dump(model: BaseModel) -> dict[str, Any]:
    """DTO → dict serializable a JSON para el resultado que ve el modelo."""
    return model.model_dump(mode="json")
