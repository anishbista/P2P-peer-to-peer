class DomainError(Exception):
    """A broken business rule. `code` is stable: the mobile app translates it."""

    status_code = 400

    def __init__(self, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.field = field


class NotAllowed(DomainError):
    status_code = 403


class Conflict(DomainError):
    status_code = 409
