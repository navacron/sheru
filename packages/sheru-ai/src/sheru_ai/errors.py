"""Provider failures, reduced to the kinds a caller can act on."""

import re


class ProviderError(Exception):
    """Base class. The message is safe to show and contains no credentials."""


class AuthError(ProviderError):
    """Missing or rejected credentials."""


class ContextOverflowError(ProviderError):
    """The request is longer than the model or server allows."""


class TransientError(ProviderError):
    """Rate limits, overload, timeouts and dropped connections. Trying later may work."""


# Servers have no common code for this, so the wording is the only signal some of them give.
_OVERFLOW = re.compile(
    r"context.{0,20}(length|window|size).{0,40}(exceed|limit|maximum|too)"
    r"|(exceed|greater than|longer than|maximum).{0,40}context.{0,20}(length|window|size)"
    r"|prompt.{0,10}too long",
    re.IGNORECASE | re.DOTALL,
)


def looks_like_overflow(message: str) -> bool:
    return bool(_OVERFLOW.search(message))
