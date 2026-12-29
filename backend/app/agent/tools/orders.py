"""Herramientas sobre pedidos: consulta, listado, cancelación y cambio de dirección."""

from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.agent.tools.base import DestructiveTool, NoArgs, Tool, ToolServices, dump
from app.dtos.common import NonBlank

OrderId = Annotated[int, Field(gt=0, description="Número del pedido, p. ej. 3.")]


class OrderArgs(BaseModel):
    order_id: OrderId


class ChangeAddressArgs(BaseModel):
    order_id: OrderId
    new_address: Annotated[
        NonBlank,
        StringConstraints(max_length=200),
        Field(description="Dirección de envío completa: calle, número, código postal y ciudad."),
    ]


# --- Lectura -------------------------------------------------------------------------


class GetOrder(Tool):
    name = "get_order"
    description = "Consulta un pedido del cliente: estado, productos, total y dirección."
    args_model = OrderArgs

    def run(self, s: ToolServices, user_id: int, args: OrderArgs) -> dict[str, Any]:
        return dump(s.orders.get_order(user_id, args.order_id))


class ListOrders(Tool):
    name = "list_orders"
    description = "Lista todos los pedidos del cliente, del más reciente al más antiguo."
    args_model = NoArgs

    def run(self, s: ToolServices, user_id: int, args: NoArgs) -> dict[str, Any]:
        return {"orders": [dump(o) for o in s.orders.list_orders(user_id)]}


# --- Destructivas --------------------------------------------------------------------


class CancelOrder(DestructiveTool):
    name = "cancel_order"
    description = (
        "Cancela un pedido (solo si está pendiente o pagado) y repone el stock. "
        "Requiere confirmación del cliente: el sistema se la pedirá."
    )
    args_model = OrderArgs

    def precheck(self, s: ToolServices, user_id: int, args: OrderArgs) -> None:
        s.orders.ensure_can_cancel(user_id, args.order_id)

    def confirmation(self, args: OrderArgs) -> str:
        return f"Cancelar el pedido {args.order_id}"

    def run(self, s: ToolServices, user_id: int, args: OrderArgs) -> dict[str, Any]:
        return dump(s.orders.cancel_order(user_id, args.order_id))


class ChangeAddress(DestructiveTool):
    name = "change_address"
    description = (
        "Cambia la dirección de envío de un pedido (solo antes de enviarse). "
        "Requiere confirmación del cliente: el sistema se la pedirá."
    )
    args_model = ChangeAddressArgs

    def precheck(self, s: ToolServices, user_id: int, args: ChangeAddressArgs) -> None:
        s.orders.ensure_can_change_address(user_id, args.order_id)

    def confirmation(self, args: ChangeAddressArgs) -> str:
        return f"Cambiar la dirección del pedido {args.order_id} a «{args.new_address}»"

    def run(self, s: ToolServices, user_id: int, args: ChangeAddressArgs) -> dict[str, Any]:
        return dump(s.orders.change_address(user_id, args.order_id, args.new_address))
