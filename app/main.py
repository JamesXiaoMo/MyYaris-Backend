from contextlib import asynccontextmanager
from datetime import timedelta
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.assistant import router as assistant_router
from app.api.auth import router as auth_router
from app.api.control import router as control_router
from app.api.dj import router as dj_router
from app.api.destinations import router as destinations_router, api_v1_router as nav_v1_router
from app.api.favorites import folders_router as favorite_folders_router, router as favorites_router
from app.api.health import router as health_router
from app.api.local_playback import router as local_playback_router
from app.api.music import router as music_router
from app.api.netease import router as netease_router
from app.api.offline import router as offline_router
from app.api.tasks import router as tasks_router
from app.api.trips import router as trips_router
from app.api.vehicle import router as vehicle_router
from app.api.voice import router as voice_router
from app.config import settings
from app.repositories.database import Base, engine
from app.repositories.migrations import run_db_migrations
from app.services.voice_service import clean_stale_audio_files


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    settings.init_directories()
    run_db_migrations(engine)
    clean_stale_audio_files()
    from app.repositories.database import SessionLocal
    from app.services.control_service import command_queue_manager
    with SessionLocal() as db:
        await command_queue_manager.recover_from_db(db)
        if settings.OBD_TELEMETRY_RETENTION_DAYS:
            from app.repositories.models import ObdTelemetryLog, utc_now
            cutoff = utc_now() - timedelta(days=settings.OBD_TELEMETRY_RETENTION_DAYS)
            db.query(ObdTelemetryLog).filter(ObdTelemetryLog.recorded_at < cutoff).delete(
                synchronize_session=False
            )
            db.commit()
    yield
    # Shutdown actions
    clean_stale_audio_files()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="MyYaris Navigation Backend - Dispatches destinations to Ottocast P3 Pro",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(assistant_router)
app.include_router(auth_router)
app.include_router(destinations_router)
app.include_router(nav_v1_router)
app.include_router(tasks_router)
app.include_router(trips_router)
app.include_router(vehicle_router)
app.include_router(voice_router)
app.include_router(music_router)
app.include_router(netease_router)
app.include_router(local_playback_router)
app.include_router(offline_router)
app.include_router(control_router)
app.include_router(dj_router)
app.include_router(favorites_router)
app.include_router(favorite_folders_router)



if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.HOST, port=settings.PORT, reload=True)
