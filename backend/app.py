"""Music Visualizer — FastAPI Ana Sunucu Giriş Noktası.

Hem PC masaüstü penceresine (`desktop/launcher.py`) hem de aynı Wi-Fi ağındaki
telefonlara hizmet verir:
- /api/search            : YouTube (yt-dlp) + Audius yedek şarkı arama
- /api/stream/yt/{id}    : Range + CORS destekli tam sürüm ses akışı
- /api/store             : PC & Telefon ortak SQLite çalma listesi/ayar senkronizasyonu
- /api/lrclib/{path}     : Senkronize şarkı sözü proxy'si
- /api/network-info      : Telefon bağlantısı için yerel IP ve QR kodu
- /                      : PC & Mobil arayüz (frontend/index.html)
"""

from __future__ import annotations

import socket
import sys
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.database import LibraryDatabase
from backend.routes import create_api_router, get_local_ip

FRONTEND_DIR = BASE_DIR / "frontend"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "music_visualizer.db"
DEFAULT_PORT = 8000


def find_available_port(preferred: int = DEFAULT_PORT, max_tries: int = 20) -> int:
    """Tercih edilen port doluysa sıradaki boş portu döndürür."""
    for port in range(preferred, preferred + max_tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return preferred


def create_app(port: int = DEFAULT_PORT, db_path: Optional[Path] = None) -> FastAPI:
    app = FastAPI(
        title="Music Visualizer API",
        version="2.1.0",
        description="PC masaüstü ve Wi-Fi mobil müzik görselleştirici backend'i",
    )
    app.state.port = port

    db = LibraryDatabase(db_path or DB_PATH)
    app.state.db = db

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def no_cache_frontend(request: Request, call_next):
        response = await call_next(request)
        if not request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(create_api_router(db))

    @app.get("/")
    async def index():
        return FileResponse(FRONTEND_DIR / "index.html")

    @app.get("/manifest.json")
    async def manifest():
        return FileResponse(FRONTEND_DIR / "manifest.json", media_type="application/manifest+json")

    if FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app


app = create_app()


def run_server(port: Optional[int] = None) -> None:
    """Sunucuyu doğrudan (tarayıcı modu için) başlatır."""
    active_port = port or find_available_port(DEFAULT_PORT)
    server_app = create_app(port=active_port)
    ip = get_local_ip()
    print("=" * 56)
    print("  Music Visualizer (FastAPI) çalışıyor!")
    print(f"  PC      : http://localhost:{active_port}")
    print(f"  Telefon : http://{ip}:{active_port}")
    print("=" * 56)
    uvicorn.run(server_app, host="0.0.0.0", port=active_port, log_level="warning")


if __name__ == "__main__":
    run_server()
