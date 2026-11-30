"""Concurrencia real: dos conexiones a PostgreSQL modifican el mismo pedido a la vez.

A diferencia del resto de tests, aquí los datos se confirman de verdad (la otra
conexión no vería una transacción sin confirmar) y se borran al terminar.
"""

import threading
import time

import pytest
from sqlalchemy import Engine, delete
from sqlmodel import Session

from app.models import DogSize, Order, OrderItem, OrderStatus, Product, ProductCategory, User
from app.repositories import UnitOfWork
from app.services import InvalidOrderState, OrderService

STOCK_AFTER_PURCHASE = 8
QUANTITY = 2


@pytest.fixture
def committed_order(engine: Engine):
    """Usuario, producto y pedido `pending` confirmados en la BD de tests."""
    with Session(engine) as session:
        user = User(name="Concurrente", email="concurrente@example.com", password_hash="x")
        product = Product(
            slug="pelota-concurrente", name="Pelota concurrente", category=ProductCategory.BALLS,
            description="-", price_cents=500, stock=STOCK_AFTER_PURCHASE, material="-",
            dog_size=DogSize.ALL,
        )
        session.add_all([user, product])
        session.flush()
        order = Order(
            user_id=user.id, total_cents=500 * QUANTITY, shipping_address="Calle 1",
            items=[OrderItem(product_id=product.id, quantity=QUANTITY, unit_price_cents=500)],
        )
        session.add(order)
        session.commit()
        ids = (user.id, product.id, order.id)

    yield ids

    user_id, product_id, order_id = ids
    with Session(engine) as session:
        session.exec(delete(OrderItem).where(OrderItem.order_id == order_id))
        session.exec(delete(Order).where(Order.id == order_id))
        session.exec(delete(Product).where(Product.id == product_id))
        session.exec(delete(User).where(User.id == user_id))
        session.commit()


def test_concurrent_cancellations_restock_only_once(engine, committed_order):
    user_id, product_id, order_id = committed_order
    errors: list[Exception] = []

    def cancel_in_other_connection() -> None:
        with Session(engine) as session:
            try:
                OrderService(UnitOfWork(session)).cancel_order(user_id, order_id)
            except Exception as exc:  # se comprueba en el hilo principal
                errors.append(exc)

    with Session(engine) as first:
        service = OrderService(UnitOfWork(first))
        # La primera transacción bloquea el pedido antes de que arranque la segunda.
        assert UnitOfWork(first).orders.get_for_update(order_id) is not None

        second = threading.Thread(target=cancel_in_other_connection)
        second.start()
        time.sleep(0.3)  # la segunda queda esperando el bloqueo
        assert second.is_alive(), "la segunda cancelación debería estar bloqueada"

        service.cancel_order(user_id, order_id)  # confirma y libera el bloqueo

    second.join(timeout=5)
    assert not second.is_alive()

    # La segunda leyó el pedido ya cancelado: 409 en vez de reponer otra vez.
    assert len(errors) == 1 and isinstance(errors[0], InvalidOrderState)
    with Session(engine) as session:
        assert session.get(Order, order_id).status == OrderStatus.CANCELLED
        assert session.get(Product, product_id).stock == STOCK_AFTER_PURCHASE + QUANTITY
