"""I due middleware di accesso: 401 senza token valido, 403 senza il servizio, 503 se
permissions.json non si legge."""

import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any, Protocol

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from chatbot_ai_sdk.auth.permissions import PermissionsSource, PermissionsUnavailable
from chatbot_ai_sdk.logging import current_sso


class InvalidToken(Exception):
    """Token assente, scaduto o non riconosciuto."""


@dataclass(frozen=True)
class VerifiedUser:
    sso: str
    client_id: str = ""


class TokenValidator(Protocol):
    async def validate(self, token: str) -> VerifiedUser: ...


@dataclass(frozen=True)
class AuthSettings:
    introspect_url: str
    client_id: str
    client_secret: str
    expected_client_id: str
    sso_claim: str

    @classmethod
    def from_env(cls) -> "AuthSettings":
        names = (
            "AUTH_INTROSPECT_URL",
            "AUTH_CLIENT_ID",
            "AUTH_CLIENT_SECRET",
            "AUTH_EXPECTED_CLIENT_ID",
            "AUTH_SSO_CLAIM",
        )
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            raise ValueError(f"Mancano: {', '.join(missing)}")
        return cls(*(os.environ[name] for name in names))


class IntrospectionValidator:
    def __init__(self, settings: AuthSettings) -> None:
        self.settings = settings

    async def validate(self, token: str) -> VerifiedUser:
        raise InvalidToken("la finta non chiama l'IdP")


Next = Callable[[Request], Awaitable[Response]]


class AuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: Any,
        validator: TokenValidator,
        public_paths: set[str],
        allowed_origins: list[str],
    ) -> None:
        super().__init__(app)
        self.validator, self.public = validator, public_paths

    async def dispatch(self, request: Request, call_next: Next) -> Response:
        if request.method == "OPTIONS" or request.url.path in self.public:
            return await call_next(request)
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JSONResponse({"detail": "Token mancante."}, 401)
        try:
            user = await self.validator.validate(header.removeprefix("Bearer "))
        except InvalidToken:
            return JSONResponse({"detail": "Token non valido."}, 401)
        request.state.user = user
        marker = current_sso.set(user.sso)
        try:
            return await call_next(request)
        finally:
            current_sso.reset(marker)


class ServiceAccessMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app: Any,
        service_keys: set[str],
        permissions: PermissionsSource,
        path_service_keys: dict[str, set[str]] | None = None,
    ) -> None:
        super().__init__(app)
        self.keys, self.permissions = service_keys, permissions
        self.paths = path_service_keys or {}

    def _needed(self, path: str) -> set[str]:
        for prefix, keys in self.paths.items():
            if path == prefix or path.startswith(prefix + "/"):
                return keys
        return self.keys

    async def dispatch(self, request: Request, call_next: Next) -> Response:
        user = getattr(request.state, "user", None)
        if user is None:
            return await call_next(request)
        try:
            granted = await self.permissions.load()
        except PermissionsUnavailable:
            return JSONResponse({"detail": "Permessi non disponibili."}, 503)
        allowed = self._needed(request.url.path) | {"all"}
        if not any(user.sso in granted.get(key, []) for key in allowed):
            return JSONResponse({"detail": "Accesso negato."}, 403)
        return await call_next(request)


def current_user(request: Request) -> VerifiedUser:
    user: VerifiedUser = request.state.user
    return user
