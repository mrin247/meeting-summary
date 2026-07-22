class NotFoundError(Exception):
    """Raised when a requested resource does not exist."""


class UpstreamServiceError(Exception):
    """Raised when an upstream dependency (e.g. OpenAI) fails.

    status_code lets the API layer map this to the right HTTP response
    (429 rate limit, 504 timeout, 502 bad gateway, ...).
    """

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code
