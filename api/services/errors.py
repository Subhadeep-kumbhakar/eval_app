"""Domain errors raised by services and mapped to HTTP status codes in api.main."""


class ServiceError(Exception):
    status_code = 400

    def __init__(self, detail: str, headers: dict = None):
        super().__init__(detail)
        self.detail = detail
        self.headers = headers


class BadRequest(ServiceError):
    status_code = 400


class Unauthorized(ServiceError):
    status_code = 401


class Forbidden(ServiceError):
    status_code = 403


class NotFound(ServiceError):
    status_code = 404


class Conflict(ServiceError):
    status_code = 409


class ServiceUnavailable(ServiceError):
    status_code = 503


def require_role(current_user: dict, role: str, detail: str) -> None:
    """Raise Forbidden unless the authenticated user has the given role."""
    if current_user.get("role") != role:
        raise Forbidden(detail)
