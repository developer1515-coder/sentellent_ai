class DomainException(Exception):
    """Base domain exception."""

    def __init__(self, message: str, code: str = "DOMAIN_ERROR"):
        self.message = message
        self.code = code
        super().__init__(message)


class EntityNotFoundError(DomainException):
    def __init__(self, entity: str, id: str):
        super().__init__(f"{entity} with id '{id}' not found", "NOT_FOUND")


class DuplicateEntityError(DomainException):
    def __init__(self, entity: str, field: str, value: str):
        super().__init__(
            f"{entity} with {field}='{value}' already exists", "DUPLICATE"
        )


class UnauthorizedError(DomainException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, "UNAUTHORIZED")


class ForbiddenError(DomainException):
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, "FORBIDDEN")


class TenantNotFoundError(EntityNotFoundError):
    def __init__(self, id: str):
        super().__init__("Tenant", id)


class UserNotFoundError(EntityNotFoundError):
    def __init__(self, id: str):
        super().__init__("User", id)


class ConversationNotFoundError(EntityNotFoundError):
    def __init__(self, id: str):
        super().__init__("Conversation", id)


class MemoryNodeNotFoundError(EntityNotFoundError):
    def __init__(self, id: str):
        super().__init__("MemoryNode", id)


class OAuthTokenNotFoundError(EntityNotFoundError):
    def __init__(self, user_id: str, provider: str):
        super().__init__("OAuthToken", f"user={user_id}, provider={provider}")


class OAuthTokenExpiredError(DomainException):
    def __init__(self):
        super().__init__("OAuth token has expired and could not be refreshed", "TOKEN_EXPIRED")


class ExternalServiceError(DomainException):
    def __init__(self, service: str, detail: str = ""):
        super().__init__(
            f"External service '{service}' error: {detail}", "EXTERNAL_SERVICE_ERROR"
        )


class InvalidTokenError(DomainException):
    def __init__(self):
        super().__init__("Invalid or expired token", "INVALID_TOKEN")


class RateLimitError(DomainException):
    def __init__(self):
        super().__init__("Rate limit exceeded", "RATE_LIMIT_EXCEEDED")
