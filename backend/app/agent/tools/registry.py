"""Registro explícito: lo que no está en esta lista, el modelo no puede pedirlo."""

from app.agent.tools.base import Tool
from app.agent.tools.orders import CancelOrder, ChangeAddress, GetOrder, ListOrders
from app.agent.tools.tickets import OpenTicket

TOOLS: dict[str, Tool] = {
    tool.name: tool
    for tool in (GetOrder(), ListOrders(), CancelOrder(), ChangeAddress(), OpenTicket())
}
