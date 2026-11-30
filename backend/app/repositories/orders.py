from sqlmodel import col, select

from app.models import Order
from app.repositories.base import Repository


class OrderRepository(Repository[Order]):
    model = Order

    def get_for_update(self, order_id: int) -> Order | None:
        """
        El pedido bloqueado (`SELECT … FOR UPDATE`) hasta el fin de la transacción.
        Dos cambios simultáneos del mismo pedido se serializan.
        """
        statement = (
            select(Order)
            .where(Order.id == order_id)
            .with_for_update()
            .execution_options(populate_existing=True) # `populate_existing` refresca los productos que la sesión ya tuviera cargados."
        )
        return self.session.exec(statement).first()

    def list_for_user(self, user_id: int) -> list[Order]:
        """Pedidos de un usuario, del más reciente al más antiguo."""
        return self.find(
            Order.user_id == user_id,
            order_by=(col(Order.created_at).desc(), col(Order.id).desc()),
        )
