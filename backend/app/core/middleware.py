"""Checks that run before any route: CSRF origin, body size, security headers."""

import json
from secrets import token_hex

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
MAX_BODY = 100_000
CSP = b"content-security-policy"
HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
    (b"cross-origin-opener-policy", b"same-origin"),
    (b"cross-origin-resource-policy", b"same-origin"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
    (CSP, b"default-src 'none'; frame-ancestors 'none'"),
    (b"cache-control", b"no-store"),
]


class _TooBig(Exception):
    pass


class Guard:
    """Plain ASGI middleware (wraps HTTP only; sockets do their own check)."""

    def __init__(self, app, origins: list[str], production: bool):
        self.app, self.origins, self.production = app, set(origins), production

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k: v for k, v in scope["headers"]}
        request_id = token_hex(8)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                # The development-only docs page needs scripts; nothing else does.
                docs = not self.production and scope["path"] == "/api/docs"
                safe = [h for h in HEADERS if not (docs and h[0] == CSP)]
                message["headers"] = [
                    *message["headers"],
                    *safe,
                    (b"x-request-id", request_id.encode()),
                ]
                if self.production:
                    message["headers"].append(
                        (b"strict-transport-security", b"max-age=31536000; includeSubDomains")
                    )
            await send(message)

        # CSRF: a browser always sends Origin on these methods and other sites can't fake it.
        if scope["method"] not in SAFE_METHODS:
            if headers.get(b"origin", b"").decode("latin-1") not in self.origins:
                return await _reply(
                    send_with_headers, 403, "BAD_ORIGIN", "Request from an unknown site"
                )

        length = headers.get(b"content-length", b"0")
        if not length.isdigit() or int(length) > MAX_BODY:
            return await _reply(send_with_headers, 413, "TOO_LARGE", "That request is too large")

        seen, too_big, replied = 0, False, False

        async def limited_receive():
            nonlocal seen, too_big
            message = await receive()
            seen += len(message.get("body", b""))
            if seen > MAX_BODY:  # chunked bodies have no Content-Length, so count as well
                too_big = True
                raise _TooBig
            return message

        async def checked_send(message):
            nonlocal replied
            if not too_big:
                return await send_with_headers(message)
            if not replied:  # whatever the app answers, the real reason is the size
                replied = True
                await _reply(send_with_headers, 413, "TOO_LARGE", "That request is too large")

        await self.app(scope, limited_receive, checked_send)


async def _reply(send, status, code, message):
    body = json.dumps({"error": {"code": code, "message": message}}).encode()
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [(b"content-type", b"application/json")],
        }
    )
    await send({"type": "http.response.body", "body": body})
