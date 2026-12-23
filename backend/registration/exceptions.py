class RegistrationError(Exception):
    """Domain error. `code` is stable: the mobile app translates it."""

    status_code = 400

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class TooManyRequests(RegistrationError):
    status_code = 429


class StepNotAllowed(RegistrationError):
    status_code = 409


class ProviderUnavailable(RegistrationError):
    status_code = 503

    def __init__(self):
        super().__init__("provider_unavailable", "This service is not configured yet.")
