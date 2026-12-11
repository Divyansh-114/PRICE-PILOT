from datetime import timezone
from io import BytesIO
import logging
from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from . import calculators, schemas
from .database import (
    ChatMessage, ChatSession, Comparison, DealAssessment, Prediction, Preference, SavedVehicle,
    Session, User, VehicleRecord, now,
)
from .providers import assistant_tools, interval_results, require, verified_explanation
from .model_evaluation import model_intelligence
from .reports import report
from .security import COOKIE, HASHER, current_user, password_matches, set_session, token_hash

LOG = logging.getLogger(__name__)
router = APIRouter()
MAX_IMAGE = 6 * 1024 * 1024
MAX_PIXELS = 22_000_000


def database(request: Request):
    with request.app.state.sessions() as db:
        yield db


DB = Annotated[object, Depends(database)]


def rate(request, group, limit):
    if request.app.state.config.rate_limit_enabled:
        address = request.client.host if request.client else "unknown"
        request.app.state.limiter.hit(address, group, limit)


def own(db, table, key, user):
    record = db.scalar(select(table).where(table.id == key, table.user_id == user.id))
    if record is None:
        raise HTTPException(404, "Record not found.")
    return record


def validate(callable_, *args):
    try:
        return callable_(*args)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error


def user_data(db, user):
    preferences = db.get(Preference, user.id)
    return {"id": user.id, "name": user.name, "email": user.email, "theme": preferences.theme if preferences else "system"}


def created_at(record):
    stamp = record.created_at
    return (stamp.replace(tzinfo=timezone.utc) if stamp.tzinfo is None else stamp).isoformat()


def record_data(record):
    return {**record.result, "id": record.id}


def valuation(request, data, explain=False):
    state = request.app.state
    price_model = require(state.price)
    price = validate(price_model.predict, [data.vehicle])[0]
    intervals = interval_results(state.interval, data.vehicle, price)
    interval = intervals[0] if intervals else None
    config = state.config
    deal = None if data.asking_price is None else calculators.analyze_deal(
        schemas.Deal(estimated_price=price, asking_price=data.asking_price), config.fair_percent, config.high_percent)
    if deal and interval:
        deal["within_calibrated_interval"] = interval["lower"] <= data.asking_price <= interval["upper"]
    return {"vehicle": data.vehicle.model_dump(), "price": price, "model_version": price_model.version,
            "created_at": now().isoformat(), "interval": interval, "intervals": intervals,
            "explanation": verified_explanation(state.explanation, data.vehicle, price) if explain else None,
            "asking_price": data.asking_price, "deal": deal}


def pdf(result):
    return Response(report(result), media_type="application/pdf",
                    headers={"Content-Disposition": 'attachment; filename="price-pilot-valuation.pdf"'})


@router.get("/health")
def health(request: Request, db: DB):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "available", "price": request.app.state.price.status()["state"]}


@router.get("/models/status")
def model_status(request: Request):
    state = request.app.state
    return {key: getattr(state, key).status() for key in (
        "price", "explanation", "damage", "forecast", "interval", "recommendation", "market", "chat"
    )}


@router.get("/models/telemetry")
def model_telemetry(request: Request):
    state = request.app.state
    return {"original_price": state.original_price.monitor.snapshot(),
            "mlflow_tracking_configured": bool(state.config.mlflow_tracking_uri)}


@router.get("/models/intelligence")
def model_intelligence_route(request: Request):
    return model_intelligence(request.app.state)


@router.post("/auth/register", status_code=201)
def register(data: schemas.Register, request: Request, response: Response, db: DB):
    rate(request, "auth", 15)
    user = User(name=data.name, email=data.email.casefold(), password_hash=HASHER.hash(data.password))
    db.add(user)
    try:
        db.flush()
        db.add(Preference(user_id=user.id, theme="system"))
        set_session(db, response, request, user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account already uses this email.")
    return user_data(db, user)


@router.post("/auth/login")
def login(data: schemas.Credentials, request: Request, response: Response, db: DB):
    rate(request, "auth", 15)
    user = db.scalar(select(User).where(User.email == data.email.casefold()))
    if not password_matches(user.password_hash if user else None, data.password):
        raise HTTPException(401, "Email or password is incorrect.")
    set_session(db, response, request, user)
    return user_data(db, user)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: DB):
    if token := request.cookies.get(COOKIE):
        db.execute(delete(Session).where(Session.token_hash == token_hash(token)))
        db.commit()
    response.delete_cookie(COOKIE, path="/", secure=request.app.state.config.secure_cookies,
                           samesite="none" if request.app.state.config.cross_site_cookies else "lax")


@router.get("/auth/me")
def me(request: Request, db: DB):
    return user_data(db, current_user(db, request))


@router.patch("/auth/me")
def update_me(data: schemas.Profile, request: Request, db: DB):
    user = current_user(db, request)
    user.name = data.name
    db.merge(Preference(user_id=user.id, theme=data.theme))
    db.commit()
    return user_data(db, user)


@router.get("/dashboard")
def dashboard(request: Request, db: DB):
    user = current_user(db, request, required=False)
    if not user:
        return {"predictions": 0, "saved": 0, "comparisons": 0, "deals": 0, "recent": []}
    counts = {
        key: db.scalar(select(func.count()).select_from(table).where(table.user_id == user.id))
        for key, table in {"predictions": Prediction, "saved": SavedVehicle, "comparisons": Comparison}.items()
    }
    recent = db.scalars(select(Prediction).where(Prediction.user_id == user.id).order_by(Prediction.id.desc()).limit(5)).all()
    deal_count = db.scalar(select(func.count()).select_from(DealAssessment).where(DealAssessment.user_id == user.id))
    return {**counts, "deals": deal_count, "recent": [record_data(item) for item in recent]}


@router.get("/vehicles/options")
def options(request: Request):
    price = request.app.state.original_price
    if price.options_data is None:
        raise HTTPException(503, "Vehicle options are unavailable.")
    return price.options()


@router.get("/vehicles/catalogue")
def catalogue(request: Request, q: Annotated[str, Query(max_length=100)] = "", limit: Annotated[int, Query(ge=1, le=40)] = 20):
    return require(request.app.state.market).catalogue(q, limit)


@router.post("/predict")
def predict(data: schemas.ValuationRequest, request: Request, db: DB):
    rate(request, "prediction", 45)
    result = valuation(request, data)
    user = current_user(db, request, required=False)
    if user is None:
        return {**result, "id": None}
    vehicle = VehicleRecord(user_id=user.id, specs=result["vehicle"])
    db.add(vehicle)
    db.flush()
    record = Prediction(user_id=user.id, vehicle_id=vehicle.id, price=result["price"],
                        model_version=result["model_version"], result=result)
    db.add(record)
    if result["deal"]:
        db.add(DealAssessment(user_id=user.id, result=result["deal"]))
    db.commit()
    return record_data(record)


@router.post("/explain")
def explain(data: schemas.ValuationRequest, request: Request):
    rate(request, "explanation", 14)
    result = valuation(request, data, explain=True)
    return {"explanation": result["explanation"], "model_version": result["model_version"]}


@router.post("/deal/analyze")
def deal(data: schemas.Deal, request: Request, db: DB):
    rate(request, "deal", 60)
    config = request.app.state.config
    result = calculators.analyze_deal(data, config.fair_percent, config.high_percent)
    if user := current_user(db, request, required=False):
        db.add(DealAssessment(user_id=user.id, result=result))
        db.commit()
    return result


@router.post("/compare")
def compare(data: schemas.Compare, request: Request, db: DB):
    rate(request, "prediction", 45)
    user = current_user(db, request) if data.save else None
    model = require(request.app.state.price)
    prices = validate(model.predict, data.vehicles)
    rows = []
    for index, (car, price) in enumerate(zip(data.vehicles, prices)):
        cost = calculators.ownership(data.ownership[index]) if data.ownership else None
        rows.append({"vehicle": car.model_dump(), "price": price, "ownership": cost})
    if user:
        item = Comparison(user_id=user.id, result=rows)
        db.add(item)
        db.commit()
    return {"vehicles": rows, "model_version": model.version, "id": item.id if user else None}


@router.get("/comparisons")
def comparisons(request: Request, db: DB):
    user = current_user(db, request)
    records = db.scalars(select(Comparison).where(Comparison.user_id == user.id).order_by(Comparison.id.desc()).limit(60))
    return [{"id": row.id, "vehicles": row.result, "created_at": created_at(row)} for row in records]


@router.post("/recommend")
def recommend(data: schemas.Recommend, request: Request):
    return require(request.app.state.recommendation).recommend(data)


@router.post("/depreciation/predict", response_model=schemas.ForecastResult, response_model_exclude_none=True)
def forecast(data: schemas.ForecastRequest, request: Request):
    rate(request, "forecast", 16)
    return validate(require(request.app.state.forecast).forecast, data)


def decode_image(contents: bytes, content_type: str):
    formats = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}
    if content_type not in formats:
        raise HTTPException(415, "Upload JPEG, PNG or WebP photos.")
    if not 0 < len(contents) <= MAX_IMAGE:
        raise HTTPException(413, "Each photo must be no larger than 6 MiB.")
    try:
        with Image.open(BytesIO(contents), formats=[formats[content_type]]) as source:
            width, height = source.size
            if max(width, height) > 8000 or width * height > MAX_PIXELS:
                raise HTTPException(413, "Photos must be at most 8,000 pixels per edge and 22 megapixels.")
            if getattr(source, "is_animated", False):
                raise HTTPException(415, "Upload a still photo.")
            source.verify()
        with Image.open(BytesIO(contents), formats=[formats[content_type]]) as source:
            return ImageOps.exif_transpose(source).convert("RGB")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError) as error:
        raise HTTPException(422, "The uploaded file is not a supported, readable photo.") from error


def detect_one(model, raw, mime):
    with decode_image(raw, mime) as image:
        result = schemas.DamageResult.model_validate(model.detect(image))
        if (result.width, result.height) != image.size:
            raise ValueError("Damage provider returned dimensions that do not match the image")
        return result


@router.post("/damage/detect", response_model=list[schemas.DamageResult])
async def damage(request: Request, files: Annotated[list[UploadFile], File(min_length=1, max_length=4)]):
    rate(request, "damage", 8)
    model = require(request.app.state.damage)
    results = []
    for file in files:
        content = await file.read(MAX_IMAGE + 1)
        results.append(await run_in_threadpool(detect_one, model, content, file.content_type or ""))
    return results


@router.get("/market/overview")
def market(request: Request, brand: str | None = None, fuel: str | None = None,
           transmission: str | None = None, seller: str | None = None):
    return require(request.app.state.market).overview(brand, fuel, transmission, seller)


@router.get("/market/trends")
def market_trends(request: Request):
    return require(request.app.state.market).trends()


@router.post("/chat")
def chat(data: schemas.ChatRequest, request: Request, db: DB):
    rate(request, "chat", 8)
    user = current_user(db, request)
    state = request.app.state
    provider = require(state.chat)
    session = own(db, ChatSession, data.session_id, user) if data.session_id else None
    messages = []
    if session:
        rows = db.scalars(select(ChatMessage).where(ChatMessage.session_id == session.id)
                          .order_by(ChatMessage.id.desc()).limit(12)).all()
        messages = [{"role": row.role, "content": row.content} for row in reversed(rows)]
    messages.append({"role": "user", "content": data.message})
    db.rollback()
    try:
        answer = provider.answer(messages, assistant_tools(
            state.price, state.explanation, state.recommendation, state.config, state.interval, state.forecast,
        ))
    except httpx.TimeoutException:
        LOG.warning("Assistant upstream request timed out")
        raise HTTPException(504, "The assistant took too long to respond. Try again in a moment.") from None
    except httpx.HTTPStatusError as error:
        code = error.response.status_code
        LOG.warning("Assistant upstream HTTP status: %s", code)
        if code == 429:
            raise HTTPException(429, "The assistant’s capacity is temporarily exhausted. Try again later.") from None
        raise HTTPException(502, "The assistant provider is temporarily unavailable.") from None
    except Exception as error:
        LOG.warning("Assistant provider failed: %s", type(error).__name__)
        raise HTTPException(502, "The assistant provider is temporarily unavailable.") from None
    if session is None:
        session = ChatSession(user_id=user.id)
        db.add(session)
        db.flush()
    db.add_all([
        ChatMessage(session_id=session.id, role="user", content=data.message),
        ChatMessage(session_id=session.id, role="assistant", content=answer["message"]),
    ])
    db.commit()
    return {**answer, "session_id": session.id}


@router.get("/chat/sessions")
def chat_sessions(request: Request, db: DB):
    user = current_user(db, request)
    sessions = db.scalars(select(ChatSession).where(ChatSession.user_id == user.id).order_by(ChatSession.id.desc()).limit(30))
    return [{"id": item.id, "created_at": created_at(item)} for item in sessions]


@router.get("/chat/sessions/{session_id}")
def chat_messages(session_id: int, request: Request, db: DB):
    user = current_user(db, request)
    own(db, ChatSession, session_id, user)
    messages = db.scalars(select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(ChatMessage.id.desc()).limit(100)).all()
    return [{"role": row.role, "content": row.content} for row in reversed(messages)]


@router.post("/calculators/emi")
def emi(data: schemas.EMI):
    return calculators.emi(data)


@router.post("/calculators/ownership")
def ownership(data: schemas.Ownership):
    return calculators.ownership(data)


@router.get("/predictions/history")
def history(request: Request, db: DB, before: int | None = None, limit: Annotated[int, Query(ge=1, le=100)] = 50):
    user = current_user(db, request)
    records = select(Prediction).where(Prediction.user_id == user.id)
    if before is not None:
        records = records.where(Prediction.id < before)
    return [record_data(row) for row in db.scalars(records.order_by(Prediction.id.desc()).limit(limit))]


@router.get("/predictions/{prediction_id}")
def get_prediction(prediction_id: int, request: Request, db: DB):
    return record_data(own(db, Prediction, prediction_id, current_user(db, request)))


@router.post("/vehicles/save", status_code=201)
def save_vehicle(data: schemas.SaveVehicle, request: Request, db: DB):
    user = current_user(db, request)
    own(db, Prediction, data.prediction_id, user)
    db.add(SavedVehicle(user_id=user.id, prediction_id=data.prediction_id))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if not db.scalar(select(SavedVehicle).where(SavedVehicle.user_id == user.id, SavedVehicle.prediction_id == data.prediction_id)):
            raise
    return {"prediction_id": data.prediction_id}


@router.get("/vehicles/saved")
def saved(request: Request, db: DB):
    user = current_user(db, request)
    rows = db.scalars(select(Prediction).join(SavedVehicle).where(
        SavedVehicle.user_id == user.id, Prediction.user_id == user.id).order_by(SavedVehicle.id.desc()).limit(100))
    return [record_data(row) for row in rows]


@router.delete("/vehicles/saved/{prediction_id}", status_code=204)
def unsave(prediction_id: int, request: Request, db: DB):
    user = current_user(db, request)
    db.execute(delete(SavedVehicle).where(SavedVehicle.prediction_id == prediction_id, SavedVehicle.user_id == user.id))
    db.commit()


@router.get("/reports/{prediction_id}")
def saved_report(prediction_id: int, request: Request, db: DB):
    rate(request, "explanation", 14)
    item = own(db, Prediction, prediction_id, current_user(db, request))
    result = record_data(item)
    model = request.app.state.price
    if model.status()["state"] == "available" and item.model_version == model.version:
        vehicle = schemas.Vehicle.model_validate(result["vehicle"])
        result["explanation"] = verified_explanation(request.app.state.explanation, vehicle, item.price)
    return pdf(result)


@router.post("/reports")
def public_report(data: schemas.ValuationRequest, request: Request):
    rate(request, "explanation", 14)
    return pdf(valuation(request, data, explain=True))
