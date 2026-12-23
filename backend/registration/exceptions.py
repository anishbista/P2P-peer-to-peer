from core.exceptions import DomainError


class RegistrationError(DomainError):
    pass


class TooManyRequests(RegistrationError):
    status_code = 429


class StepNotAllowed(RegistrationError):
    status_code = 409


class ProviderUnavailable(RegistrationError):
    status_code = 503

    def __init__(self):
        super().__init__("provider_unavailable", "This service is not configured yet.")
