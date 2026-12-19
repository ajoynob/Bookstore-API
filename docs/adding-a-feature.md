# How to add a new feature: Product

A worked example. Follow it top to bottom and you get `/api/v1/products` with
full CRUD, validation, auth and tests.

Work from the data outwards, so each step only uses things that already exist:

```
1 migration → 2 model + errors → 3 DTO → 4 repository → 5 service
                                  → 6 routes → 7 wiring → 8 tests → 9 run
```

Decide these before writing code:

| Question | Answer for Product |
|---|---|
| Fields | `name`, `sku`, `price`, `stock` |
| What must be unique? | `sku` |
| Business rules | `sku` is stored in upper case; price and stock cannot be negative |
| Who can call it? | read: anyone; write: logged-in users |

## 1. Migration

New file `migrations/002_create_products.sql`. Never edit `001_init.sql`: it has
already run on other machines.

```sql
CREATE TABLE products (
    id         BIGSERIAL PRIMARY KEY,
    name       TEXT NOT NULL,
    sku        TEXT NOT NULL UNIQUE,
    price      NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    stock      INTEGER NOT NULL CHECK (stock >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

## 2. Domain model and errors

Add to the end of `app/models.py`:

```python
@dataclass(frozen=True)
class NewProduct:
    name: str
    sku: str
    price: Decimal
    stock: int


@dataclass(frozen=True)
class Product(NewProduct):
    id: int
```

Add to `app/errors.py`, next to the other error classes:

```python
class ProductNotFoundError(AppError):
    status_code = 404
    code = "product_not_found"
    message = "product not found"


class DuplicateProductError(AppError):
    status_code = 409
    code = "product_already_exists"
    message = "a product with this sku already exists"
```

The global handlers already turn these into JSON responses.

## 3. DTO (request and response)

New file `app/schemas/product.py`:

```python
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models import NewProduct, Product


class ProductRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=200)
    sku: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9-]+$")
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    stock: int = Field(ge=0, le=1_000_000)

    def to_domain(self) -> NewProduct:
        return NewProduct(**self.model_dump())


class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    price: float
    stock: int

    @classmethod
    def from_domain(cls, product: Product) -> "ProductResponse":
        return cls.model_validate(product, from_attributes=True)


class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    limit: int
    offset: int
```

## 4. Repository

Add the contract to `app/repositories/base.py`, and add `NewProduct, Product`
to its `from app.models import ...` line:

```python
class ProductRepository(Protocol):
    def list_page(self, limit: int, offset: int) -> list[Product]: ...
    def get(self, product_id: int) -> Product | None: ...
    def create(self, product: NewProduct) -> Product: ...
    def update(self, product_id: int, product: NewProduct) -> Product | None: ...
    def delete(self, product_id: int) -> bool: ...
```

New file `app/repositories/product_repository.py`:

```python
from dataclasses import asdict

from psycopg.errors import UniqueViolation
from psycopg_pool import ConnectionPool

from app.errors import DuplicateProductError
from app.models import NewProduct, Product

COLUMNS = "id, name, sku, price, stock"


class PostgresProductRepository:
    def __init__(self, pool: ConnectionPool):
        self._pool = pool

    def list_page(self, limit: int, offset: int) -> list[Product]:
        with self._pool.connection() as conn:
            rows = conn.execute(
                f"SELECT {COLUMNS} FROM products ORDER BY id LIMIT %s OFFSET %s",
                (limit, offset),
            ).fetchall()
        return [Product(**row) for row in rows]

    def get(self, product_id: int) -> Product | None:
        with self._pool.connection() as conn:
            row = conn.execute(
                f"SELECT {COLUMNS} FROM products WHERE id = %s", (product_id,)
            ).fetchone()
        return Product(**row) if row else None

    def create(self, product: NewProduct) -> Product:
        try:
            with self._pool.connection() as conn:
                row = conn.execute(
                    f"""
                    INSERT INTO products (name, sku, price, stock)
                    VALUES (%(name)s, %(sku)s, %(price)s, %(stock)s)
                    RETURNING {COLUMNS}
                    """,
                    asdict(product),
                ).fetchone()
        except UniqueViolation as error:
            raise DuplicateProductError() from error
        return Product(**row)

    def update(self, product_id: int, product: NewProduct) -> Product | None:
        try:
            with self._pool.connection() as conn:
                row = conn.execute(
                    f"""
                    UPDATE products
                    SET name = %(name)s, sku = %(sku)s, price = %(price)s,
                        stock = %(stock)s, updated_at = now()
                    WHERE id = %(id)s
                    RETURNING {COLUMNS}
                    """,
                    {**asdict(product), "id": product_id},
                ).fetchone()
        except UniqueViolation as error:
            raise DuplicateProductError() from error
        return Product(**row) if row else None

    def delete(self, product_id: int) -> bool:
        with self._pool.connection() as conn:
            cursor = conn.execute("DELETE FROM products WHERE id = %s", (product_id,))
            return cursor.rowcount > 0
```

## 5. Service

New file `app/services/product_service.py`. Business rules go here, not in the
route or the SQL.

```python
from dataclasses import replace

from app.errors import ProductNotFoundError
from app.models import NewProduct, Product
from app.repositories.base import ProductRepository


class ProductService:
    def __init__(self, products: ProductRepository):
        self._products = products

    def list_products(self, limit: int, offset: int) -> list[Product]:
        return self._products.list_page(limit, offset)

    def get_product(self, product_id: int) -> Product:
        product = self._products.get(product_id)
        if product is None:
            raise ProductNotFoundError()
        return product

    def create_product(self, product: NewProduct) -> Product:
        return self._products.create(self._normalise(product))

    def update_product(self, product_id: int, product: NewProduct) -> Product:
        updated = self._products.update(product_id, self._normalise(product))
        if updated is None:
            raise ProductNotFoundError()
        return updated

    def delete_product(self, product_id: int) -> None:
        if not self._products.delete(product_id):
            raise ProductNotFoundError()

    @staticmethod
    def _normalise(product: NewProduct) -> NewProduct:
        return replace(product, sku=product.sku.upper())
```

## 6. Routes

New file `app/api/products.py`:

```python
from flask import Blueprint, request

from app.api.helpers import container, json_body, jwt_required
from app.schemas.book import PageQuery
from app.schemas.product import ProductListResponse, ProductRequest, ProductResponse

products_bp = Blueprint("products", __name__)

PRODUCT_ID = "<int(max=9223372036854775807):product_id>"


@products_bp.get("")
def list_products():
    page = PageQuery.model_validate(request.args.to_dict())
    products = container().product_service.list_products(page.limit, page.offset)
    return ProductListResponse(
        items=[ProductResponse.from_domain(p) for p in products],
        limit=page.limit,
        offset=page.offset,
    ).model_dump(mode="json")


@products_bp.get(f"/{PRODUCT_ID}")
def get_product(product_id: int):
    product = container().product_service.get_product(product_id)
    return ProductResponse.from_domain(product).model_dump(mode="json")


@products_bp.post("")
@jwt_required
def create_product():
    dto = ProductRequest.model_validate(json_body())
    product = container().product_service.create_product(dto.to_domain())
    return ProductResponse.from_domain(product).model_dump(mode="json"), 201


@products_bp.put(f"/{PRODUCT_ID}")
@jwt_required
def update_product(product_id: int):
    dto = ProductRequest.model_validate(json_body())
    product = container().product_service.update_product(product_id, dto.to_domain())
    return ProductResponse.from_domain(product).model_dump(mode="json")


@products_bp.delete(f"/{PRODUCT_ID}")
@jwt_required
def delete_product(product_id: int):
    container().product_service.delete_product(product_id)
    return "", 204
```

`PageQuery` now serves two features. A good follow-up is to move it to
`app/schemas/common.py`.

## 7. Wiring

In `app/api/__init__.py`, import the blueprint and register it:

```python
from app.api.products import products_bp

# inside register_blueprints()
app.register_blueprint(products_bp, url_prefix=f"{API_PREFIX}/products")
```

In `app/container.py`:

```python
from app.repositories.product_repository import PostgresProductRepository
from app.services.product_service import ProductService

# new field in the Container dataclass
    product_service: ProductService

# new argument in build_container(), inside Container(...)
        product_service=ProductService(PostgresProductRepository(pool)),
```

## 8. Tests

In `tests/conftest.py`, add the imports and a fake repository:

```python
from app.errors import DuplicateProductError
from app.models import Product
from app.services.product_service import ProductService


class FakeProducts:
    def __init__(self):
        self.rows: dict[int, Product] = {}
        self.next_id = 1

    def _check_unique(self, product, ignore_id=None):
        if any(r.sku == product.sku and r.id != ignore_id for r in self.rows.values()):
            raise DuplicateProductError()

    def list_page(self, limit, offset):
        return [self.rows[i] for i in sorted(self.rows)][offset : offset + limit]

    def get(self, product_id):
        return self.rows.get(product_id)

    def create(self, product):
        self._check_unique(product)
        created = Product(**vars(product), id=self.next_id)
        self.rows[created.id] = created
        self.next_id += 1
        return created

    def update(self, product_id, product):
        if product_id not in self.rows:
            return None
        self._check_unique(product, ignore_id=product_id)
        self.rows[product_id] = Product(**vars(product), id=product_id)
        return self.rows[product_id]

    def delete(self, product_id):
        return self.rows.pop(product_id, None) is not None
```

In the `client` fixture, add to `Container(...)`:

```python
        product_service=ProductService(FakeProducts()),
```

New file `tests/test_products.py`:

```python
PRODUCTS = "/api/v1/products"
PRODUCT = {"name": "Keyboard", "sku": "kb-01", "price": 59.90, "stock": 5}


def test_create_and_read(client, auth_header):
    created = client.post(PRODUCTS, json=PRODUCT, headers=auth_header)
    assert created.status_code == 201
    assert created.get_json()["sku"] == "KB-01"  # business rule
    assert client.get(f"{PRODUCTS}/{created.get_json()['id']}").status_code == 200


def test_duplicate_sku_ignores_case(client, auth_header):
    client.post(PRODUCTS, json=PRODUCT, headers=auth_header)
    again = client.post(PRODUCTS, json={**PRODUCT, "sku": "KB-01"}, headers=auth_header)
    assert again.status_code == 409


def test_negative_stock_is_rejected(client, auth_header):
    response = client.post(PRODUCTS, json={**PRODUCT, "stock": -1}, headers=auth_header)
    assert response.status_code == 400


def test_create_needs_a_token(client):
    assert client.post(PRODUCTS, json=PRODUCT).status_code == 401
```

## 9. Run and check

```bash
pytest

# Docker: rebuilds the image, then the migrate service applies 002
docker compose up --build

# Without Docker
python -m app.db.migrate
flask --app wsgi run --debug --port 8000
```

Add to `rest.http` and send it after **Login**:

```http
### Create a product
POST {{api}}/products
Authorization: Bearer {{login.response.body.access_token}}
Content-Type: application/json

{
  "name": "Keyboard",
  "sku": "kb-01",
  "price": 59.90,
  "stock": 5
}
```

## Before you open a pull request

- [ ] New migration file; no applied migration edited
- [ ] SQL only in the repository, with `%s` parameters
- [ ] Business rules only in the service
- [ ] Input validated by a DTO; response lists only what may leave the server
- [ ] Write routes have `@jwt_required`
- [ ] Tests cover success, invalid input, duplicate and missing token
- [ ] README API table and `rest.http` updated
