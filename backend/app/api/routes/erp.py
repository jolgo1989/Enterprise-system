import logging
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from supabase import Client

from app.api.deps import get_db_admin, require_module, require_permission
from app.repositories import products as repo
from app.schemas.product import (
    Product,
    ProductCreate,
    ProductPage,
    ProductUpdate,
    StockAdjustment,
)
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

# Every route in this router requires access to the ERP module.
# Routes that change data also require the "products:write" permission.
router = APIRouter(
    prefix="/erp/products",
    tags=["erp"],
    dependencies=[Depends(require_module("erp"))],
)


def _run(operation: Callable[[], object]):
    """Run a database operation; turn unexpected failures into a generic 503."""
    try:
        return operation()
    except repo.DuplicateSkuError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A product with this SKU already exists",
        ) from None
    except repo.InsufficientStockError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Not enough stock for this adjustment",
        ) from None
    except Exception as error:
        logger.error("Product operation failed: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
    )


@router.get("", response_model=ProductPage)
def list_products(
    search: Annotated[str | None, Query(max_length=100)] = None,
    include_inactive: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    client: Client = Depends(get_db_admin),
) -> ProductPage:
    rows, total = _run(
        lambda: repo.list_products(client, search, include_inactive, limit, offset)
    )
    return ProductPage(items=rows, total=total)


@router.post("", response_model=Product, status_code=status.HTTP_201_CREATED)
def create_product(
    body: ProductCreate,
    current_user: CurrentUser = Depends(require_permission("products:write")),
    client: Client = Depends(get_db_admin),
) -> Product:
    # mode="json" turns the Decimal price into text, which PostgREST accepts as numeric.
    row = _run(
        lambda: repo.create_product(
            client, body.model_dump(mode="json"), current_user.id
        )
    )
    return Product(**row)


@router.get("/{product_id}", response_model=Product)
def get_product(product_id: UUID, client: Client = Depends(get_db_admin)) -> Product:
    row = _run(lambda: repo.get_product(client, str(product_id)))
    if row is None:
        raise _not_found()
    return Product(**row)


@router.patch(
    "/{product_id}",
    response_model=Product,
    dependencies=[Depends(require_permission("products:write"))],
)
def update_product(
    product_id: UUID,
    body: ProductUpdate,
    client: Client = Depends(get_db_admin),
) -> Product:
    changes = body.model_dump(mode="json", exclude_unset=True)
    row = _run(lambda: repo.update_product(client, str(product_id), changes))
    if row is None:
        raise _not_found()
    return Product(**row)


@router.post("/{product_id}/stock", response_model=Product)
def adjust_product_stock(
    product_id: UUID,
    body: StockAdjustment,
    current_user: CurrentUser = Depends(require_permission("products:write")),
    client: Client = Depends(get_db_admin),
) -> Product:
    row = _run(
        lambda: repo.adjust_stock(
            client, str(product_id), body.delta, body.reason, current_user.id
        )
    )
    if row is None:
        raise _not_found()
    return Product(**row)
