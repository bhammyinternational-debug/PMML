from urllib.parse import parse_qs
from app.main import app as fastapi_app


async def app(scope, receive, send):
    if scope["type"] == "http":
        qs = parse_qs(scope.get("query_string", b"").decode())
        if "__path" in qs:
            new_path = "/" + qs["__path"][0].lstrip("/")
            scope = dict(scope)
            scope["path"] = new_path
            scope["raw_path"] = new_path.encode()
    await fastapi_app(scope, receive, send)
