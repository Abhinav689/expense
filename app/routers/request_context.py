import os
from typing import Optional

from fastapi import Request


def _from_request(request: Request, keys: tuple[str, ...]) -> Optional[str]:
    for key in keys:
        query_value = request.query_params.get(key)
        if query_value not in (None, ""):
            return query_value

        # Also support header style variants from mobile/web clients.
        header_candidates = (
            key,
            key.replace("_", "-"),
            f"x-{key}",
            f"x-{key.replace('_', '-')}",
        )
        for header_key in header_candidates:
            header_value = request.headers.get(header_key)
            if header_value not in (None, ""):
                return header_value
    return None


def resolve_company_id(request: Request, *candidates: Optional[int]) -> int:
    for value in candidates:
        if value is not None:
            return int(value)

    raw = _from_request(
        request,
        ("company_id", "companyId", "user_company_id", "userCompanyID", "company"),
    )
    if raw not in (None, ""):
        return int(raw)

    return int(os.getenv("COMPANY_ID", "2"))


def resolve_user_id(request: Request, *candidates: Optional[int]) -> Optional[int]:
    for value in candidates:
        if value is not None:
            return int(value)

    raw = _from_request(
        request,
        ("executive_id", "executiveId", "user_id", "userId", "loggedin_user_id"),
    )
    if raw not in (None, ""):
        return int(raw)
    return None


def resolve_user_type(request: Request, *candidates: Optional[int]) -> Optional[int]:
    for value in candidates:
        if value is not None:
            return int(value)

    raw = _from_request(
        request,
        ("user_type", "userType", "loggedin_user_type"),
    )
    if raw not in (None, ""):
        return int(raw)
    return None


def resolve_login_context(request: Request) -> dict:
    """
    Read logged-in context values that frontend stores after login.
    Supports both query params and headers.
    """
    return {
        "userId": resolve_user_id(request),
        "userType": resolve_user_type(request),
        "mobile": _from_request(request, ("mobile", "user_mobile", "mobile_number")),
        "token": _from_request(request, ("token", "access_token", "authorization")),
        "r_token": _from_request(request, ("r_token", "refresh_token")),
        "companyId": resolve_company_id(request),
        "branchId": _from_request(request, ("branch_id", "branchId")),
        "countryId": _from_request(request, ("country_id", "countryId")),
        "currencyId": _from_request(request, ("currency_id", "currencyId")),
    }
