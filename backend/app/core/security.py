from functools import lru_cache
from typing import Any

import jwt
from jwt import PyJWKClient

from app.core.config import get_settings

# Supabase signs access tokens with an asymmetric key (ES256 or RS256).
# Listing the allowed algorithms explicitly blocks "algorithm confusion" attacks.
ALLOWED_ALGORITHMS = ["ES256", "RS256"]
TOKEN_AUDIENCE = "authenticated"


class InvalidTokenError(Exception):
    """The token is missing, malformed, expired or not issued by our Supabase project."""


class AuthServiceUnavailableError(Exception):
    """The backend cannot verify tokens (Supabase URL missing or keys unreachable)."""


@lru_cache
def _get_jwks_client(jwks_url: str) -> PyJWKClient:
    # PyJWKClient downloads Supabase's PUBLIC keys and caches them for 5 minutes.
    return PyJWKClient(jwks_url, timeout=10)


def verify_access_token(token: str) -> dict[str, Any]:
    """Verify a Supabase access token and return its claims.

    Checks the signature (against the project's public keys), the expiration,
    the audience and the issuer. Raises InvalidTokenError if any check fails.
    """
    base_url = get_settings().supabase_url.rstrip("/")
    if not base_url:
        raise AuthServiceUnavailableError("SUPABASE_URL is not configured")

    issuer = f"{base_url}/auth/v1"
    jwks_client = _get_jwks_client(f"{issuer}/.well-known/jwks.json")

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=ALLOWED_ALGORITHMS,
            audience=TOKEN_AUDIENCE,
            issuer=issuer,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except jwt.PyJWKClientConnectionError as error:
        raise AuthServiceUnavailableError(
            "Could not download the signing keys"
        ) from error
    except jwt.PyJWTError as error:
        raise InvalidTokenError("Invalid or expired token") from error
