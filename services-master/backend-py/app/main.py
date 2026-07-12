from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .database.session import initialize_database
from .routers.health import router as health_router
from .routers.realtime import router as realtime_router
from .routers.scripts import router as scripts_router
from .routers.watch import router as watch_router

app = FastAPI(title='K20 Farm Master', version='0.1.0')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(health_router)
app.include_router(scripts_router)
app.include_router(watch_router)
app.include_router(realtime_router)


@app.on_event('startup')
def on_startup() -> None:
    initialize_database()


@app.get('/')
def root() -> JSONResponse:
    dashboard_dist = Path(__file__).resolve().parents[3] / 'dashboard-fe' / 'dist'
    return JSONResponse(
        {
            'service': 'services-master-backend',
            'dashboardDistExists': dashboard_dist.exists(),
            'message': 'Build dashboard-fe rồi restart backend để serve static files.',
        }
    )


def _mount_dashboard() -> None:
    dashboard_dist = Path(__file__).resolve().parents[3] / 'dashboard-fe' / 'dist'
    if dashboard_dist.exists():
        app.mount('/', StaticFiles(directory=dashboard_dist, html=True), name='dashboard')


_mount_dashboard()
