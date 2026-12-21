from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.database.session import Base, async_engine
from app.api.v1 import (
    activity,
    auth,
    users,
    skin,
    body,
    wellness,
    products,
    recommendations,
    assistant,
    progress,
    account,
)
from app.rag.retriever import retriever


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure database tables exist
    if settings.ENVIRONMENT != "production":
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    # Auto-index knowledge documents on startup
    try:
        retriever.ingest_documents()
    except Exception:
        if settings.ENVIRONMENT == "production":
            raise
        print("Knowledge indexing unavailable")

    yield

    # Shutdown
    await async_engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="SkinFit AI: Comprehensive Skin, Body & Wellness Analysis and Recommendation System",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers under API_V1_STR
api_v1 = settings.API_V1_STR
app.include_router(activity.router, prefix=api_v1)
app.include_router(auth.router, prefix=api_v1)
app.include_router(users.router, prefix=api_v1)
app.include_router(skin.router, prefix=api_v1)
app.include_router(body.router, prefix=api_v1)
app.include_router(wellness.router, prefix=api_v1)
app.include_router(products.router, prefix=api_v1)
app.include_router(recommendations.router, prefix=api_v1)
app.include_router(assistant.router, prefix=api_v1)
app.include_router(progress.router, prefix=api_v1)
app.include_router(account.router, prefix=api_v1)


@app.get("/health", tags=["Health"])
async def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "llm_provider": settings.LLM_PROVIDER,
        "embedding_provider": settings.EMBEDDING_PROVIDER,
        "indexed_passages": len(getattr(retriever, "docs", [])),
        "vector_store": "postgres" if retriever.pg else "lexical",
    }


@app.get("/", tags=["Root"])
async def root():
    return {
        "message": "Welcome to SkinFit AI API",
        "docs": "/docs",
        "health": "/health",
        "version": settings.VERSION,
    }


from fastapi import Request
from fastapi.responses import JSONResponse
from collections import OrderedDict
from time import monotonic
from sqlalchemy import text

windows = OrderedDict()


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method == "POST":
        key = (request.client.host if request.client else "unknown", request.url.path)
        now = monotonic()
        start, count = windows.pop(key, (now, 0))
        if now - start >= 60:
            start, count = now, 0
        windows[key] = (start, count + 1)
        if len(windows) > 4096:
            windows.popitem(last=False)
        if count >= 30:
            return JSONResponse({"detail": "Retry in one minute"}, 429)
        size = request.headers.get("content-length", "0")
        if (
            not size.isdigit()
            or int(size) > settings.MAX_UPLOAD_SIZE_MB * 1048576 + 65536
        ):
            return JSONResponse({"detail": "Upload too large"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/ready")
async def ready():
    async with async_engine.connect() as conn:
        await conn.execute(text("select id from users limit 1"))
    return {"status": "ready"}


@app.get("/api/v1/models")
def models():
    from app.ai.vision.registry import health

    return health()


from fastapi.exceptions import RequestValidationError


@app.exception_handler(RequestValidationError)
async def safe_validation(request: Request, exc: RequestValidationError):
    # Never return passwords or raw image bytes in validation errors.
    return JSONResponse(
        {"detail": [{"loc": list(e["loc"]), "msg": e["msg"]} for e in exc.errors()]},
        status_code=422,
    )
