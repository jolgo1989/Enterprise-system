import logging
from collections.abc import Callable
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from supabase import Client

from app.api.deps import get_db_admin, require_module
from app.repositories import customers as repo
from app.schemas.customer import Customer, CustomerCreate, CustomerPage, CustomerUpdate
from app.schemas.user import CurrentUser

logger = logging.getLogger(__name__)

# Every route in this router requires access to the CRM module.
router = APIRouter(
    prefix="/crm/customers",
    tags=["crm"],
    dependencies=[Depends(require_module("crm"))],
)


def _run(operation: Callable[[], object]):
    """Run a database operation; turn unexpected failures into a generic 503."""
    try:
        return operation()
    except repo.DuplicateEmailError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A customer with this email already exists",
        ) from None

    except repo.CustomerInUseError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Customer has orders and cannot be deleted",
        ) from None

    except Exception as error:
        logger.error("Customer operation failed: %s: %s", type(error).__name__, error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        ) from error


def _not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found"
    )


@router.get("", response_model=CustomerPage)
def list_customers(
    search: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    client: Client = Depends(get_db_admin),
) -> CustomerPage:
    rows, total = _run(lambda: repo.list_customers(client, search, limit, offset))
    return CustomerPage(items=rows, total=total)


@router.post("", response_model=Customer, status_code=status.HTTP_201_CREATED)
def create_customer(
    body: CustomerCreate,
    current_user: CurrentUser = Depends(require_module("crm")),
    client: Client = Depends(get_db_admin),
) -> Customer:
    row = _run(lambda: repo.create_customer(client, body.model_dump(), current_user.id))
    return Customer(**row)


@router.get("/{customer_id}", response_model=Customer)
def get_customer(customer_id: UUID, client: Client = Depends(get_db_admin)) -> Customer:
    row = _run(lambda: repo.get_customer(client, str(customer_id)))
    if row is None:
        raise _not_found()
    return Customer(**row)


@router.patch("/{customer_id}", response_model=Customer)
def update_customer(
    customer_id: UUID,
    body: CustomerUpdate,
    client: Client = Depends(get_db_admin),
) -> Customer:
    changes = body.model_dump(exclude_unset=True)
    row = _run(lambda: repo.update_customer(client, str(customer_id), changes))
    if row is None:
        raise _not_found()
    return Customer(**row)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: UUID, client: Client = Depends(get_db_admin)
) -> Response:
    deleted = _run(lambda: repo.delete_customer(client, str(customer_id)))
    if not deleted:
        raise _not_found()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
