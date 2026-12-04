"""Shared skip/limit pagination for list endpoints."""
from dataclasses import dataclass

from fastapi import Query

DEFAULT_PAGE_SIZE = 200
MAX_PAGE_SIZE = 500


@dataclass
class Page:
    skip: int = 0
    limit: int = DEFAULT_PAGE_SIZE


def pagination(
    skip: int = Query(0, ge=0, description="Number of rows to skip"),
    limit: int = Query(DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE, description="Maximum rows to return"),
) -> Page:
    return Page(skip=skip, limit=limit)
