from urllib.parse import parse_qs
from app.main import app as fastapi_app


async def app(scope, receive, send):
    if scope["type"] == "http":
        qs = parse_qs(scope.get("query_string", b"").decode())
        if "__path" in qs:
            scope = dict(scope)
            scope["path"] = "/" + qs["__path"][0].lstrip("/")
    await fastapi_app(scope, receive, send)
