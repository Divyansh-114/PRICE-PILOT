"""Expose the normal FastAPI app through the Vercel Python function."""
from urllib.parse import parse_qsl, urlencode

from backend.app.main import app as fastapi

API_DOCS = {"/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"}
FUNCTION_PATHS = {"/api/index", "/api/index.py"}


async def app(scope, receive, send):
    if scope["type"] == "http" and scope["path"] in FUNCTION_PATHS:
        pairs = parse_qsl(scope["query_string"].decode("ascii"), keep_blank_values=True)
        path = next((value for key, value in reversed(pairs) if key == "__pilot_path"), "")
        if path.startswith("/api/v1/") or path in API_DOCS:
            scope = {
                **scope,
                "path": path,
                "raw_path": path.encode("utf-8"),
                "query_string": urlencode([(key, value) for key, value in pairs if key != "__pilot_path"]).encode("ascii"),
            }
    await fastapi(scope, receive, send)
