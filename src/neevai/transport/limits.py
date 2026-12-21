"""Connection pool limits shared by the SDK's default HTTP clients."""

import httpx

# httpx drops an idle connection after 5 s, so calls a few seconds apart paid a new TLS
# handshake each time; the API edge keeps idle connections for at least 30 s.
KEEPALIVE_EXPIRY_S = 30.0

DEFAULT_LIMITS = httpx.Limits(
    max_connections=100,
    max_keepalive_connections=20,
    keepalive_expiry=KEEPALIVE_EXPIRY_S,
)
