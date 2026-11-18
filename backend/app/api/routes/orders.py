import logging
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from app.api.deps import get_db_admin, require_module, require_permission
from app.repositories import orders as repo
from app.schemas.order import OrderCreate, OrderDetail, OrderPage, OrderStatus
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

# Every route requires the ERP module. Creating needs "orders:create", cancelling "orders:cancel".
router = APIRouter(
    prefix="/erp/orders",
    tags=["erp"],
    dependencies=[Depends(require_module("erp"))],
)


def _conflict(message: str, error: repo.OrderRuleError) -> HTTPException:
    suffix = f": {error.detail}" if error.detail else ""
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT, detail=f"{message}{suffix}"
    )


def _run(operation: Callable[[], object]):
    """Run a database operation, turning business rules into clear HTTP errors."""
    try:
        return operation()
    except repo.UnknownCustomerError as error:
        raise HTTPException(status_code=422, detail="Customer not found") from error
    except repo.UnknownProductError as error:
        raise HTTPException(status_code=422, detail="Product not found") from error
    except repo.InvalidOrderError as error:
        raise HTTPException(status_code=422, detail="Invalid order items") from error
    except repo.ProductUnavailableError as error:
        raise _conflict("Product is not available", error) from error
    except repo.NotEnoughStockError as error:
        raise _conflict("Not enough stock", error) from error
    except repo.OrderAlreadyCancelledError as error:
        raise HTTPException(
            status_code=409, detail="Order is already cancelled"
        ) from error
    except repo.OrderNotFoundError as error:
        raise HTTPException(status_code=404, detail="Order not found") from error
    except HTTPException:
        raise
    except Exception as error:
        logger.error("Order operation failed: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error


def _load_detail(client: Client, order_id: str) -> OrderDetail:
    row = _run(lambda: repo.get_order(client, order_id))
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    return OrderDetail(**row)


@router.get("", response_model=OrderPage)
def list_orders(
    order_status: Annotated[OrderStatus | None, Query(alias="status")] = None,
    customer_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    client: Client = Depends(get_db_admin),
) -> OrderPage:
    customer = str(customer_id) if customer_id else None
    rows, total = _run(
        lambda: repo.list_orders(client, order_status, customer, limit, offset)
    )
    return OrderPage(items=rows, total=total)


@router.get("/{order_id}", response_model=OrderDetail)
def get_order(order_id: UUID, client: Client = Depends(get_db_admin)) -> OrderDetail:
    return _load_detail(client, str(order_id))


@router.post("", response_model=OrderDetail, status_code=status.HTTP_201_CREATED)
def create_order(
    body: OrderCreate,
    current_user: CurrentUser = Depends(require_permission("orders:create")),
    client: Client = Depends(get_db_admin),
) -> OrderDetail:
    items = [
        {"product_id": str(item.product_id), "quantity": item.quantity}
        for item in body.items
    ]
    order_id = _run(
        lambda: repo.create_order(
            client, str(body.customer_id), current_user.id, body.notes, items
        )
    )
    return _load_detail(client, order_id)


@router.post("/{order_id}/cancel", response_model=OrderDetail)
def cancel_order(
    order_id: UUID,
    current_user: CurrentUser = Depends(require_permission("orders:cancel")),
    client: Client = Depends(get_db_admin),
) -> OrderDetail:
    _run(lambda: repo.cancel_order(client, str(order_id), current_user.id))
    return _load_detail(client, str(order_id))
