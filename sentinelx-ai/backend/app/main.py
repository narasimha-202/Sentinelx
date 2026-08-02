import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.services.firebase_service import init_firebase
from app.routers import incidents, dashboard

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinelx")

app = FastAPI(
    title="SentinelX AI — Disaster Intelligence Platform",
    description="Multi-agent AI backend for disaster detection, severity "
                "assessment, rescue planning, and multilingual guidance.",
    version="1.0.0",
)

cors_kwargs = dict(
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if settings.ENV != "production":
    # Codespaces/Gitpod forward ports to dynamic *.app.github.dev / *.gitpod.io
    # URLs that can't be known ahead of time — allow them in dev only.
    cors_kwargs["allow_origin_regex"] = r"https://.*\.(app\.github\.dev|gitpod\.io)"

app.add_middleware(CORSMiddleware, **cors_kwargs)

app.include_router(incidents.router)
app.include_router(dashboard.router)


@app.on_event("startup")
async def startup():
    init_firebase()
    logger.info("SentinelX AI backend started. Env=%s", settings.ENV)


@app.get("/")
async def root():
    return {"status": "ok", "service": "SentinelX AI backend"}


@app.get("/api/health")
async def health():
    return {"status": "healthy"}
