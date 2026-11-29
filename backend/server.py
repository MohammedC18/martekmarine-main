from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Cookie, Header, Depends
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
import secrets
import bcrypt
from datetime import datetime, timezone, timedelta
import httpx
import asyncio
import certifi

try:
    import emailer
except ImportError:
    from backend import emailer


ROOT_DIR = Path(__file__).parent
if not os.environ.get("VERCEL"):
    load_dotenv(ROOT_DIR / '.env')

# MongoDB connection (initialized lazily/safely so missing/bad env vars return 503 JSON instead of crashing cold start)
mongo_url = (os.environ.get('MONGO_URL') or '').strip()
db_name = (os.environ.get('DB_NAME') or '').strip()
client = None
db = None
_mongo_init_error: Optional[str] = None
if mongo_url and db_name:
    try:
        _mongo_kwargs = {
            "serverSelectionTimeoutMS": 5000,
            "connectTimeoutMS": 5000,
        }
        if mongo_url.startswith("mongodb+srv://") or "tls=true" in mongo_url.lower() or "ssl=true" in mongo_url.lower():
            _mongo_kwargs["tlsCAFile"] = certifi.where()
        client = AsyncIOMotorClient(mongo_url, **_mongo_kwargs)
        db = client[db_name]
    except Exception as exc:
        _mongo_init_error = type(exc).__name__

# Create the main app without a prefix
app = FastAPI(title="Martek Marine Services API")

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

EMERGENT_AUTH_URL = os.environ.get(
    "EMERGENT_AUTH_URL",
    "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
)
SESSION_COOKIE_NAME = "session_token"
SESSION_TTL_DAYS = 7

# Brute-force protection: 5 failed attempts / 15-min lockout
LOGIN_ATTEMPT_LIMIT = 5
LOGIN_LOCKOUT_MINUTES = 15
RESET_TOKEN_TTL_MINUTES = 30
PASSWORD_MIN_LENGTH = 8


# ---------- Models ----------
class StatusCheck(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    client_name: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class StatusCheckCreate(BaseModel):
    client_name: str


class QuoteRequestCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    company: Optional[str] = Field(default=None, max_length=200)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=40)
    vessel: Optional[str] = Field(default=None, max_length=120)
    service: str = Field(..., min_length=1, max_length=120)
    message: str = Field(..., min_length=1, max_length=4000)


class QuoteRequest(QuoteRequestCreate):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = Field(default="new")
    reply: Optional[str] = None
    user_id: Optional[str] = None
    user_email: Optional[str] = None


class ContactMessageCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    subject: Optional[str] = Field(default=None, max_length=200)
    message: str = Field(..., min_length=1, max_length=4000)


class ContactMessage(ContactMessageCreate):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class User(BaseModel):
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None


class SessionExchangeIn(BaseModel):
    session_id: str = Field(..., min_length=1)


class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=128)
    name: Optional[str] = Field(default=None, max_length=120)


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class ForgotPasswordIn(BaseModel):
    email: EmailStr


class ResetPasswordIn(BaseModel):
    token: str = Field(..., min_length=8, max_length=200)
    password: str = Field(..., min_length=PASSWORD_MIN_LENGTH, max_length=128)


# ---------- Password / session helpers ----------
def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(plain: str, hashed: Optional[str]) -> bool:
    if not hashed:
        return False
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def _lockout_identifier(request: Request, email: str) -> str:
    # Behind k8s ingress `request.client.host` rotates between pod IPs, so lock the
    # bucket to the real caller from X-Forwarded-For (first hop) when present.
    xff = request.headers.get("x-forwarded-for") or ""
    ip = xff.split(",")[0].strip() if xff else ""
    if not ip:
        ip = (request.client.host if request.client else "unknown") or "unknown"
    return f"{ip}:{email.lower()}"


async def _check_lockout(identifier: str) -> None:
    rec = await db.login_attempts.find_one({"identifier": identifier}, {"_id": 0})
    if not rec:
        return
    until = rec.get("lockout_until")
    if isinstance(until, str):
        until = datetime.fromisoformat(until)
    if until and until.tzinfo is None:
        until = until.replace(tzinfo=timezone.utc)
    if until and until > datetime.now(timezone.utc):
        remaining = int((until - datetime.now(timezone.utc)).total_seconds() // 60) + 1
        raise HTTPException(
            status_code=429,
            detail=f"Too many failed attempts. Try again in ~{remaining} min.",
        )


async def _record_failed_attempt(identifier: str) -> None:
    rec = await db.login_attempts.find_one({"identifier": identifier}, {"_id": 0}) or {
        "identifier": identifier,
        "count": 0,
    }
    count = int(rec.get("count", 0)) + 1
    update = {"identifier": identifier, "count": count}
    if count >= LOGIN_ATTEMPT_LIMIT:
        update["lockout_until"] = (
            datetime.now(timezone.utc) + timedelta(minutes=LOGIN_LOCKOUT_MINUTES)
        ).isoformat()
        update["count"] = 0
    await db.login_attempts.update_one(
        {"identifier": identifier}, {"$set": update}, upsert=True
    )


async def _clear_attempts(identifier: str) -> None:
    await db.login_attempts.delete_one({"identifier": identifier})


async def _issue_session(user_id: str, session_token: Optional[str] = None) -> str:
    token = session_token or secrets.token_urlsafe(48)
    expires_at = datetime.now(timezone.utc) + timedelta(days=SESSION_TTL_DAYS)
    await db.user_sessions.insert_one({
        "session_token": token,
        "user_id": user_id,
        "expires_at": expires_at.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return token


def _is_https_request(request: Optional[Request]) -> bool:
    if request is None:
        return True
    proto = (request.headers.get("x-forwarded-proto") or "").split(",")[0].strip().lower()
    if proto:
        return proto == "https"
    return request.url.scheme == "https"


def _set_session_cookie(response: Response, token: str, request: Optional[Request] = None) -> None:
    is_https = _is_https_request(request)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=is_https,
        samesite="none" if is_https else "lax",
        path="/",
    )


async def _dispatch_emails(*coros) -> None:
    """Await email tasks on serverless (Vercel) so runtime doesn't freeze early; fire-and-forget elsewhere."""
    if os.environ.get("VERCEL"):
        await asyncio.gather(*coros, return_exceptions=True)
    else:
        for coro in coros:
            asyncio.create_task(coro)


# ---------- Auth helpers (session cookie / bearer) ----------
async def _get_session_token(
    session_token: Optional[str] = Cookie(default=None),
    authorization: Optional[str] = Header(default=None),
) -> Optional[str]:
    if session_token:
        return session_token
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip() or None
    return None


async def get_current_user(token: Optional[str] = Depends(_get_session_token)) -> User:
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    sess = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not sess:
        raise HTTPException(status_code=401, detail="Invalid session")

    expires_at = sess.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at and expires_at < datetime.now(timezone.utc):
        await db.user_sessions.delete_one({"session_token": token})
        raise HTTPException(status_code=401, detail="Session expired")

    user_doc = await db.users.find_one({"user_id": sess["user_id"]}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=401, detail="User not found")
    return User(**{k: user_doc.get(k) for k in ["user_id", "email", "name", "picture"]})


async def get_optional_user(token: Optional[str] = Depends(_get_session_token)) -> Optional[User]:
    if not token:
        return None
    try:
        return await get_current_user(token)
    except HTTPException:
        return None


# ---------- Basic Routes ----------
@api_router.get("/")
async def root():
    return {"message": "Martek Marine Services API"}


@api_router.get("/health")
async def health():
    if db is None:
        if _mongo_init_error:
            raise HTTPException(
                status_code=503,
                detail=f"Database configuration error ({_mongo_init_error}). Check MONGO_URL format and URL-encode special characters in the password.",
            )
        missing = [k for k in ("MONGO_URL", "DB_NAME") if not (os.environ.get(k) or "").strip()]
        raise HTTPException(
            status_code=503,
            detail=f"Database not configured. Missing environment variable(s): {', '.join(missing) or 'MONGO_URL, DB_NAME'}",
        )
    try:
        await db.command("ping")
        return {"status": "ok", "db": "connected"}
    except Exception as exc:
        logger.error(f"Healthcheck DB ping failed: {exc!r}")
        raise HTTPException(status_code=503, detail=f"Database unavailable ({type(exc).__name__})")


@api_router.post("/status", response_model=StatusCheck)
async def create_status_check(input: StatusCheckCreate):
    status_obj = StatusCheck(**input.model_dump())
    doc = status_obj.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    await db.status_checks.insert_one(doc)
    return status_obj


@api_router.get("/status", response_model=List[StatusCheck])
async def get_status_checks():
    checks = await db.status_checks.find({}, {"_id": 0}).to_list(1000)
    for c in checks:
        if isinstance(c['timestamp'], str):
            c['timestamp'] = datetime.fromisoformat(c['timestamp'])
    return checks


# ---------- Auth Routes ----------
@api_router.post("/auth/session")
async def exchange_session(payload: SessionExchangeIn, request: Request, response: Response):
    # Call Emergent Auth to validate the session_id from the URL fragment.
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    async with httpx.AsyncClient(timeout=15) as http:
        try:
            r = await http.get(
                EMERGENT_AUTH_URL,
                headers={"X-Session-ID": payload.session_id},
            )
        except httpx.HTTPError as e:
            logger.error(f"Emergent auth call failed: {e}")
            raise HTTPException(status_code=502, detail="Auth provider unavailable")

    if r.status_code != 200:
        logger.warning(f"Invalid session_id: status={r.status_code} body={r.text[:200]}")
        raise HTTPException(status_code=401, detail="Invalid session")

    data = r.json()
    email = (data.get("email") or "").lower()
    name = data.get("name") or email
    picture = data.get("picture")
    session_token = data.get("session_token")

    if not email or not session_token:
        raise HTTPException(status_code=502, detail="Malformed session payload")

    # Upsert user
    user_doc = await db.users.find_one({"email": email}, {"_id": 0})
    if user_doc:
        user_id = user_doc["user_id"]
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"name": name, "picture": picture, "updated_at": datetime.now(timezone.utc).isoformat()}}
        )
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": name,
            "picture": picture,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    await _link_legacy_quotes(user_id, email)
    await _issue_session(user_id, session_token=session_token)
    _set_session_cookie(response, session_token, request)

    return {
        "user": {"user_id": user_id, "email": email, "name": name, "picture": picture},
        "session_token": session_token,
    }


@api_router.get("/auth/me", response_model=User)
async def me(user: User = Depends(get_current_user)):
    return user


@api_router.post("/auth/logout")
async def logout(
    response: Response,
    token: Optional[str] = Depends(_get_session_token),
):
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    response.delete_cookie(SESSION_COOKIE_NAME, path="/")
    return {"ok": True}


# ---------- Email + Password Auth ----------
async def _link_legacy_quotes(user_id: str, email: str) -> None:
    linked = await db.quote_requests.update_many(
        {"email": email, "$or": [{"user_id": None}, {"user_id": {"$exists": False}}]},
        {"$set": {"user_id": user_id, "user_email": email}},
    )
    if linked.modified_count:
        logger.info(f"Linked {linked.modified_count} legacy quote(s) to user {user_id}")


@api_router.post("/auth/signup")
async def signup(payload: SignupIn, request: Request, response: Response):
    email = payload.email.lower().strip()
    name = (payload.name or email.split("@")[0]).strip()[:120]

    existing = await db.users.find_one({"email": email}, {"_id": 0})
    if existing and existing.get("password_hash"):
        raise HTTPException(
            status_code=409,
            detail="An account with that email already exists. Please sign in.",
        )

    hashed = hash_password(payload.password)
    now_iso = datetime.now(timezone.utc).isoformat()

    if existing:
        # Google-only user attaching a password to the SAME canonical identity.
        user_id = existing["user_id"]
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {"password_hash": hashed, "name": existing.get("name") or name, "updated_at": now_iso}},
        )
        user_email = existing["email"]
        user_name = existing.get("name") or name
        picture = existing.get("picture")
    else:
        user_id = f"user_{uuid.uuid4().hex[:12]}"
        await db.users.insert_one({
            "user_id": user_id,
            "email": email,
            "name": name,
            "picture": None,
            "password_hash": hashed,
            "created_at": now_iso,
        })
        user_email = email
        user_name = name
        picture = None

    await _link_legacy_quotes(user_id, email)
    token = await _issue_session(user_id)
    _set_session_cookie(response, token, request)

    logger.info(f"Signup complete for {user_email} ({user_id})")
    return {
        "user": {"user_id": user_id, "email": user_email, "name": user_name, "picture": picture},
        "session_token": token,
    }


@api_router.post("/auth/login")
async def login(payload: LoginIn, request: Request, response: Response):
    email = payload.email.lower().strip()
    identifier = _lockout_identifier(request, email)
    await _check_lockout(identifier)

    user_doc = await db.users.find_one({"email": email}, {"_id": 0})
    if not user_doc or not verify_password(payload.password, user_doc.get("password_hash")):
        await _record_failed_attempt(identifier)
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    await _clear_attempts(identifier)
    user_id = user_doc["user_id"]
    await _link_legacy_quotes(user_id, email)

    token = await _issue_session(user_id)
    _set_session_cookie(response, token, request)

    logger.info(f"Login success for {email} ({user_id})")
    return {
        "user": {
            "user_id": user_id,
            "email": user_doc["email"],
            "name": user_doc.get("name") or email,
            "picture": user_doc.get("picture"),
        },
        "session_token": token,
    }


@api_router.post("/auth/forgot-password")
async def forgot_password(payload: ForgotPasswordIn):
    email = payload.email.lower().strip()
    generic_response = {
        "ok": True,
        "message": "If an account exists for that email, a reset link has been issued.",
    }
    user_doc = await db.users.find_one({"email": email}, {"_id": 0})
    if not user_doc:
        # Don't reveal whether the email exists — same 200 response.
        logger.info(f"forgot-password: no user for {email}")
        return generic_response

    token = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=RESET_TOKEN_TTL_MINUTES)

    await db.password_reset_tokens.insert_one({
        "token": token,
        "user_id": user_doc["user_id"],
        "email": email,
        "expires_at": expires_at.isoformat(),
        "created_at": now.isoformat(),
        "used_at": None,
    })

    logger.info(
        f"Password reset issued for user={user_doc['user_id']} email={email} "
        f"expires_at={expires_at.isoformat()}"
    )

    # Graceful degradation if Resend is unconfigured.
    await _dispatch_emails(
        emailer.send_password_reset(email=email, token=token, name=user_doc.get("name"))
    )

    return generic_response


@api_router.post("/auth/reset-password")
async def reset_password(payload: ResetPasswordIn, request: Request, response: Response):
    now = datetime.now(timezone.utc)
    tok_doc = await db.password_reset_tokens.find_one({"token": payload.token}, {"_id": 0})
    if not tok_doc or tok_doc.get("used_at"):
        raise HTTPException(status_code=400, detail="Invalid or already-used reset link.")

    expires_at = tok_doc.get("expires_at")
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if not expires_at or expires_at < now:
        raise HTTPException(status_code=400, detail="This reset link has expired.")

    user_id = tok_doc["user_id"]
    hashed = hash_password(payload.password)
    await db.users.update_one(
        {"user_id": user_id},
        {"$set": {"password_hash": hashed, "updated_at": now.isoformat()}},
    )
    await db.password_reset_tokens.update_one(
        {"token": payload.token}, {"$set": {"used_at": now.isoformat()}}
    )

    # Invalidate all existing sessions so the old cookie can't be reused after a reset.
    await db.user_sessions.delete_many({"user_id": user_id})

    # Auto-login the user with a fresh session.
    user_doc = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    token = await _issue_session(user_id)
    _set_session_cookie(response, token, request)

    logger.info(f"Password reset complete for {user_doc['email']} ({user_id})")
    return {
        "ok": True,
        "user": {
            "user_id": user_id,
            "email": user_doc["email"],
            "name": user_doc.get("name") or user_doc["email"],
            "picture": user_doc.get("picture"),
        },
        "session_token": token,
    }


# ---------- Quote Routes ----------
@api_router.post("/quote", response_model=QuoteRequest, status_code=201)
async def create_quote(
    payload: QuoteRequestCreate,
    current: Optional[User] = Depends(get_optional_user),
):
    quote = QuoteRequest(**payload.model_dump())
    if current:
        quote.user_id = current.user_id
        quote.user_email = current.email
    doc = quote.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.quote_requests.insert_one(doc)
    logger.info(f"Quote {quote.id} from {quote.email} (user={quote.user_id})")

    # Email notifications — never fail the primary request.
    email_payload = {**doc, "id": quote.id, "created_at": doc['created_at']}
    await _dispatch_emails(
        emailer.send_quote_notification(email_payload),
        emailer.send_quote_acknowledgement(email_payload),
    )

    return quote


@api_router.get("/quote", response_model=List[QuoteRequest])
async def list_quotes(_: User = Depends(get_current_user)):
    items = await db.quote_requests.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    for it in items:
        if isinstance(it.get('created_at'), str):
            it['created_at'] = datetime.fromisoformat(it['created_at'])
    return items


@api_router.get("/quotes/me", response_model=List[QuoteRequest])
async def list_my_quotes(user: User = Depends(get_current_user)):
    q = {"$or": [{"user_id": user.user_id}, {"email": user.email}]}
    items = await db.quote_requests.find(q, {"_id": 0}).sort("created_at", -1).to_list(500)
    for it in items:
        if isinstance(it.get('created_at'), str):
            it['created_at'] = datetime.fromisoformat(it['created_at'])
    return items


# ---------- Contact Routes ----------
@api_router.post("/contact", response_model=ContactMessage, status_code=201)
async def create_contact(payload: ContactMessageCreate):
    msg = ContactMessage(**payload.model_dump())
    doc = msg.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.contact_messages.insert_one(doc)
    logger.info(f"Contact message received: {msg.id} from {msg.email}")
    return msg


@api_router.get("/contact", response_model=List[ContactMessage])
async def list_contacts():
    items = await db.contact_messages.find({}, {"_id": 0}).sort("created_at", -1).to_list(500)
    for it in items:
        if isinstance(it.get('created_at'), str):
            it['created_at'] = datetime.fromisoformat(it['created_at'])
    return items


# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[o.strip() for o in os.environ.get('CORS_ORIGINS', '*').split(',') if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

_init_lock: Optional[asyncio.Lock] = None
_initialized = False


async def _ensure_initialized() -> None:
    """Create indexes and (optionally) seed the admin user once per worker/cold start."""
    global _initialized, _init_lock
    if _initialized or db is None:
        return
    if _init_lock is None:
        _init_lock = asyncio.Lock()
    async with _init_lock:
        if _initialized or db is None:
            return
        try:
            await db.users.create_index("email", unique=True)
            await db.user_sessions.create_index("session_token", unique=True)
            # TTL: MongoDB auto-cleans reset tokens after expires_at (stored as ISO string won't work with expireAfterSeconds — leave as best-effort filter in code).
            await db.password_reset_tokens.create_index("token", unique=True)
            await db.password_reset_tokens.create_index("email")
            await db.login_attempts.create_index("identifier", unique=True)
            await db.quote_requests.create_index("email")
            await db.quote_requests.create_index("user_id")
        except Exception as e:
            logger.warning(f"Index creation issue: {e}")

        # Seed / refresh admin from env, if provided.
        try:
            admin_email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
            admin_password = os.environ.get("ADMIN_PASSWORD") or ""
            if admin_email and admin_password and len(admin_password) >= PASSWORD_MIN_LENGTH:
                existing = await db.users.find_one({"email": admin_email}, {"_id": 0})
                now_iso = datetime.now(timezone.utc).isoformat()
                if not existing:
                    await db.users.insert_one({
                        "user_id": f"user_{uuid.uuid4().hex[:12]}",
                        "email": admin_email,
                        "name": "Admin",
                        "picture": None,
                        "password_hash": hash_password(admin_password),
                        "role": "admin",
                        "created_at": now_iso,
                    })
                    logger.info(f"Admin seeded: {admin_email}")
                elif not verify_password(admin_password, existing.get("password_hash")):
                    await db.users.update_one(
                        {"user_id": existing["user_id"]},
                        {"$set": {"password_hash": hash_password(admin_password), "role": "admin", "updated_at": now_iso}},
                    )
                    logger.info(f"Admin password refreshed: {admin_email}")
        except Exception as e:
            logger.warning(f"Admin seed issue: {e}")
        _initialized = True


@app.middleware("http")
async def ensure_ready_middleware(request: Request, call_next):
    if request.url.path in ("/api", "/api/", "/api/health"):
        return await call_next(request)
    if db is None:
        if _mongo_init_error:
            return JSONResponse(
                status_code=503,
                content={"detail": f"Database configuration error ({_mongo_init_error})"},
            )
        missing = [k for k in ("MONGO_URL", "DB_NAME") if not (os.environ.get(k) or "").strip()]
        return JSONResponse(
            status_code=503,
            content={
                "detail": f"Database not configured. Missing environment variable(s): {', '.join(missing) or 'MONGO_URL, DB_NAME'}"
            },
        )
    await _ensure_initialized()
    return await call_next(request)


@app.on_event("startup")
async def on_startup():
    await _ensure_initialized()


@app.on_event("shutdown")
async def shutdown_db_client():
    if client is not None:
        client.close()
