from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    page: int
    limit: int
    total: int


def paginate(items: list[T], page: int, limit: int, total: int) -> Page[T]:
    return Page(items=items, page=page, limit=limit, total=total)
