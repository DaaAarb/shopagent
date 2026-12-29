"""Herramientas de escalado a una persona del equipo."""

from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints

from app.agent.tools.base import Tool, ToolServices, dump
from app.dtos.common import NonBlank


class OpenTicketArgs(BaseModel):
    subject: Annotated[
        NonBlank, StringConstraints(max_length=120), Field(description="Resumen breve del problema.")
    ]
    description: Annotated[
        NonBlank,
        StringConstraints(max_length=2000),
        Field(description="Qué ha pasado y qué necesita el cliente, con todo el detalle útil."),
    ]
    order_id: Annotated[
        int | None, Field(gt=0, description="Pedido relacionado, si lo hay.")
    ] = None


class OpenTicket(Tool):
    name = "open_ticket"
    description = (
        "Abre una incidencia para que la revise una persona del equipo. Úsala cuando "
        "no puedas resolver algo con las demás herramientas o el cliente lo pida."
    )
    args_model = OpenTicketArgs

    def run(self, s: ToolServices, user_id: int, args: OpenTicketArgs) -> dict[str, Any]:
        return dump(
            s.tickets.open_ticket(user_id, args.subject, args.description, args.order_id)
        )
