from contextlib import asynccontextmanager
import logging
import os
import re

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from .api import router
from .config import ROOT, Settings, settings
from .database import MarketMetadata, ModelMetadata, make_database
from .forecast import AgeMileageScenario
from .gemma import GEMMA_API_URL, HOSTED_MODELS, GemmaChat
from .market import HistoricalMarket, RulesRecommender
from .pricing import PriceProvider
from .price_bundle import BundlePrice, default_intervals
from .providers import OpenAICompatible, TreeExplanation, Unavailable, provider
from .security import RateLimiter

LOG = logging.getLogger(__name__)
MAX_REQUEST_BYTES = 25 * 1024 * 1024


class BodyLimit:
    def __init__(self, app, limit):
        self.app = app
        self.limit = limit

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        bytes_read = 0

        async def limited_receive():
            nonlocal bytes_read
            message = await receive()
            bytes_read += len(message.get("body", b""))
            if bytes_read > limit:
                raise HTTPException(413, "Request exceeds the size limit.")
            return message

        limit = self.limit
        length = dict(scope["headers"]).get(b"content-length", b"0")
        if length.isdigit() and int(length) > limit:
            return await JSONResponse({"detail": "Request exceeds the size limit."}, 413)(scope, receive, send)
        await self.app(scope, limited_receive, send)


def create_app(config: Settings | None = None):
    config = config or settings()
    config.validate_runtime()
    local_damage = config.environment != "production" and bool(config.damage_adapter)
    request_limit = MAX_REQUEST_BYTES if local_damage else 128 * 1024
    deployment_host = os.environ.get("VERCEL_URL", "")
    allowed_origins = list(config.origins)
    if config.serverless and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,100}\.vercel\.app", deployment_host):
        allowed_origins.append(f"https://{deployment_host}")

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        state = application.state
        engine, state.sessions = make_database(config.database_url, serverless=config.serverless)
        try:
            if engine.dialect.name == "sqlite":
                alembic = Config(str(ROOT / "backend" / "alembic.ini"))
                with engine.begin() as connection:
                    alembic.attributes["connection"] = connection
                    command.upgrade(alembic, "head")
            state.original_price = PriceProvider(config.assets_dir)
            state.original_price.load()
            state.price = provider(config.price_adapter, config, state.original_price)
            if isinstance(state.price, BundlePrice):
                default_explanation = state.price
            elif config.price_adapter:
                default_explanation = Unavailable("An explanation provider is required for the configured price model.")
            else:
                default_explanation = TreeExplanation(state.original_price)
            state.explanation = provider(config.explanation_adapter, config, default_explanation)
            data = state.original_price.data
            unavailable_data = Unavailable("The historical dataset is unavailable.", "error")
            state.market = provider(config.market_adapter, config, HistoricalMarket(data, config.dataset_updated) if data is not None else unavailable_data)
            state.recommendation = provider(config.recommendation_adapter, config, RulesRecommender(data) if data is not None else unavailable_data)
            state.forecast = (
                AgeMileageScenario(state.original_price) if config.forecast_adapter == "age-mileage"
                else provider(config.forecast_adapter, config, Unavailable("Depreciation forecasting model is not integrated yet."))
            )
            deferred_damage = Unavailable("Vehicle damage detection is deferred.", "deferred")
            state.damage = provider(config.damage_adapter, config, deferred_damage) if local_damage else deferred_damage
            state.interval = provider(config.interval_adapter, config, default_intervals(state.price))
            chat = Unavailable("The AI assistant is unavailable until a language model provider is configured.")
            if all((config.llm_url, config.llm_key, config.llm_model)):
                if config.llm_url.rstrip("/") == GEMMA_API_URL:
                    chat = (GemmaChat(config) if config.llm_model in HOSTED_MODELS
                            else Unavailable("The configured Google model is outside the free hosted Gemma allowlist.", "error"))
                else:
                    chat = OpenAICompatible(config)
            state.chat = provider(config.llm_adapter, config, chat)
            # Function workers start concurrently and can serve guests during a
            # database outage. Migrations and metadata writes stay off their cold path.
            if not config.serverless:
                with state.sessions() as db:
                    db.merge(ModelMetadata(key="price", details=state.price.status()))
                    if state.market.status()["state"] == "available":
                        db.merge(MarketMetadata(key="primary", details=state.market.metadata()))
                    db.commit()
            yield
        finally:
            engine.dispose()

    application = FastAPI(title="PRICE-PILOT 2.0 API", version="2.0.0", lifespan=lifespan,
                          max_body_size=request_limit)
    application.state.config = config
    application.state.limiter = RateLimiter()

    @application.middleware("http")
    async def policy(request: Request, call_next):
        path = request.url.path
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            origin = request.headers.get("origin")
            if (origin and origin not in allowed_origins) or request.headers.get("sec-fetch-site") == "cross-site" and not origin:
                return JSONResponse({"detail": "Request origin is not allowed."}, 403)
        if config.guest_only and (path == "/api/v1/auth" or path.startswith("/api/v1/auth/")):
            signed_out = path == "/api/v1/auth/me" and request.method == "GET"
            response = JSONResponse({"detail": "This deployment supports guest valuations."}, 401 if signed_out else 503)
        else:
            response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        if path.startswith("/api/v1/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @application.exception_handler(RequestValidationError)
    async def invalid_request(request, error):
        fields = [{"field": ".".join(map(str, item["loc"])), "message": item["msg"]} for item in error.errors()]
        return JSONResponse({"detail": "Check the submitted fields.", "fields": fields}, 422)

    @application.exception_handler(OperationalError)
    async def database_unavailable(request, error):
        LOG.warning("Database operation failed: %s", type(error.orig).__name__)
        return JSONResponse({"detail": "Account storage is temporarily unavailable. Try again shortly."}, 503)

    @application.exception_handler(Exception)
    async def unexpected_error(request, error):
        LOG.error("Unhandled API error: %s", type(error).__name__)
        return JSONResponse({"detail": "A service error occurred. Try again shortly."}, 500)

    application.add_middleware(BodyLimit, limit=request_limit)
    application.add_middleware(CORSMiddleware, allow_origins=allowed_origins, allow_credentials=True,
                               allow_methods=["GET", "POST", "PATCH", "DELETE"], allow_headers=["Content-Type"])
    if local_damage:
        from .future_damage import router as local_damage_router

        application.include_router(local_damage_router, prefix="/api/v1")
    application.include_router(router, prefix="/api/v1")
    return application


app = create_app()
