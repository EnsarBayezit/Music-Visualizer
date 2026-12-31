"""Music Visualizer — FastAPI API Rotaları."""

from __future__ import annotations

import io
import socket
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlparse

import httpx
import segno
from fastapi import APIRouter, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

from backend.database import LibraryDatabase
from backend.music_service import (
    VIDEO_ID_RE,
    download_track_audio,
    fetch_best_lyrics_text,
    invalidate_stream_cache,
    resolve_youtube_audio,
    sanitize_filename,
    search_audius,
    search_youtube,
)

LRCLIB_API = "https://lrclib.net/api"
USER_AGENT = "MusicVisualizer/2.1 (https://lrclib.net)"

ALLOWED_COVER_HOSTS = {
    "i.ytimg.com",
    "img.youtube.com",
    "lh3.googleusercontent.com",
    "yt3.ggpht.com",
}


def get_local_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def generate_qr_svg(url: str) -> str:
    qr = segno.make(url, error="m")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", xmldecl=False, scale=6, border=2, dark="#0d0d0f", light="#ffffff")
    return buf.getvalue().decode("utf-8")


def _is_allowed_cover_url(raw_url: str) -> bool:
    try:
        parsed = urlparse(raw_url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower()
    return (
        host in ALLOWED_COVER_HOSTS
        or host.endswith(".ytimg.com")
        or host.endswith(".audius.co")
        or host.endswith(".audius.org")
    )


def create_api_router(db: LibraryDatabase) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["api"])

    @router.get("/health")
    async def health(request: Request):
        return {
            "status": "ok",
            "app": "Music Visualizer",
            "port": getattr(request.app.state, "port", 8000),
            "features": ["youtube-search", "audius-fallback", "sqlite-sync", "lrclib-proxy", "qr-connect"],
        }

    @router.get("/network-info")
    async def network_info(request: Request):
        active_port = getattr(request.app.state, "port", None) or request.url.port or 8000
        ip = get_local_ip()
        local_url = f"http://localhost:{active_port}"
        mobile_url = f"http://{ip}:{active_port}"
        return {
            "ip": ip,
            "port": active_port,
            "local_url": local_url,
            "mobile_url": mobile_url,
            "qr_svg": generate_qr_svg(mobile_url),
        }

    # ------------------------------------------------------------------
    # Ortak Kütüphane (SQLite: PC <-> Telefon senkronizasyonu)
    # ------------------------------------------------------------------
    @router.get("/store")
    async def get_store():
        return db.get_store()

    @router.put("/store")
    async def put_store(payload: dict[str, Any]):
        return db.save_store(payload)

    # ------------------------------------------------------------------
    # Müzik Arama (YouTube birincil + Audius yedek)
    # ------------------------------------------------------------------
    @router.get("/search")
    async def search_tracks(
        q: str = Query(..., min_length=1, max_length=200),
        source: str = Query("auto", pattern="^(auto|youtube|audius)$"),
        limit: int = Query(18, ge=1, le=30),
    ):
        query = q.strip()
        if not query:
            return {"source": source, "tracks": []}

        if source == "audius":
            try:
                tracks = await search_audius(query, limit=limit)
                return {"source": "audius", "tracks": tracks}
            except Exception as exc:
                return JSONResponse(status_code=502, content={"error": f"Audius arama hatası: {exc}", "tracks": []})

        # auto veya youtube: önce YouTube dene
        yt_error = None
        try:
            tracks = await search_youtube(query, limit=limit)
            if tracks or source == "youtube":
                return {"source": "youtube", "tracks": tracks}
        except Exception as exc:
            yt_error = str(exc)

        # YouTube boş/hata verirse auto modda Audius yedeğine düş
        if source == "auto":
            try:
                tracks = await search_audius(query, limit=limit)
                return {"source": "audius", "fallback": True, "tracks": tracks}
            except Exception:
                pass

        return JSONResponse(
            status_code=502,
            content={"error": f"Arama servisine ulaşılamadı: {yt_error or 'Bilinmeyen hata'}", "tracks": []},
        )

    # ------------------------------------------------------------------
    # YouTube Ses Akışı Proxy'si (Range + CORS destekli -> EQ + Seek)
    # ------------------------------------------------------------------
    @router.api_route("/stream/yt/{video_id}", methods=["GET", "HEAD"])
    async def stream_youtube(video_id: str, request: Request):
        if not VIDEO_ID_RE.match(video_id):
            raise HTTPException(status_code=400, detail="Geçersiz video kimliği")

        try:
            resolved = await resolve_youtube_audio(video_id)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Ses akışı çözülemedi: {exc}") from exc

        range_header = request.headers.get("range")

        async def open_upstream(stream_info):
            req_headers = {
                "User-Agent": stream_info.headers.get(
                    "User-Agent",
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                ),
                "Accept": "*/*",
            }
            if range_header:
                req_headers["Range"] = range_header
            client = httpx.AsyncClient(timeout=httpx.Timeout(20.0, read=60.0), follow_redirects=True)
            req = client.build_request(request.method, stream_info.url, headers=req_headers)
            resp = await client.send(req, stream=True)
            return client, resp

        client, upstream = await open_upstream(resolved)
        if upstream.status_code in (403, 404, 410):
            await upstream.aclose()
            await client.aclose()
            invalidate_stream_cache(video_id)
            try:
                resolved = await resolve_youtube_audio(video_id, force_refresh=True)
                client, upstream = await open_upstream(resolved)
            except Exception as exc:
                raise HTTPException(status_code=502, detail=f"Ses akışı yenilenemedi: {exc}") from exc

        if upstream.status_code >= 400:
            code = upstream.status_code
            await upstream.aclose()
            await client.aclose()
            raise HTTPException(status_code=502, detail=f"Upstream ses hatası ({code})")

        out_headers = {
            "Accept-Ranges": "bytes",
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "no-store",
        }
        for header_name in ("content-length", "content-range"):
            val = upstream.headers.get(header_name)
            if val:
                out_headers[header_name.title()] = val

        media_type = upstream.headers.get("content-type") or resolved.mime_type

        if request.method == "HEAD":
            status_code = upstream.status_code
            await upstream.aclose()
            await client.aclose()
            return Response(status_code=status_code, headers=out_headers, media_type=media_type)

        async def body_iter():
            try:
                async for chunk in upstream.aiter_bytes(chunk_size=65536):
                    yield chunk
            finally:
                await upstream.aclose()
                await client.aclose()

        return StreamingResponse(
            body_iter(),
            status_code=upstream.status_code,
            media_type=media_type,
            headers=out_headers,
        )

    # ------------------------------------------------------------------
    # Albüm Kapağı CORS Proxy'si (Kapak Uyumu dinamik renk analizi için)
    # ------------------------------------------------------------------
    @router.get("/cover")
    async def cover_proxy(url: str = Query(..., min_length=10, max_length=1000)):
        if not _is_allowed_cover_url(url):
            raise HTTPException(status_code=400, detail="İzin verilmeyen kapak adresi")
        try:
            async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
                resp = await client.get(url, headers={"User-Agent": USER_AGENT})
            if resp.status_code >= 400:
                raise HTTPException(status_code=resp.status_code, detail="Kapak indirilemedi")
            return Response(
                content=resp.content,
                media_type=resp.headers.get("content-type", "image/jpeg"),
                headers={
                    "Access-Control-Allow-Origin": "*",
                    "Cache-Control": "public, max-age=86400",
                },
            )
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=502, detail=f"Kapak bağlantı hatası: {exc}") from exc

    # ------------------------------------------------------------------
    # Şarkı + Söz (.lrc) İndirme (Tarayıcı/Mobil ZIP & PC Masaüstü Klasör)
    # ------------------------------------------------------------------
    def _default_downloads_dir() -> Path:
        music_dir = Path.home() / "Music" / "MusicVisualizer"
        try:
            music_dir.mkdir(parents=True, exist_ok=True)
            return music_dir
        except OSError:
            fallback = Path(__file__).resolve().parent.parent / "downloads"
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback

    async def _prepare_track_bundle(payload: dict[str, Any]) -> tuple[str, bytes, str, str]:
        source = str(payload.get("source") or "").strip()
        track_id = str(payload.get("id") or "").strip()
        title = str(payload.get("title") or "Bilinmeyen").strip()
        artist = str(payload.get("artist") or "Bilinmeyen").strip()
        duration = int(payload.get("duration") or 0)
        lrc_text = str(payload.get("lrcText") or "").strip()

        if not source or not track_id:
            raise HTTPException(status_code=400, detail="Şarkı bilgisi eksik")

        try:
            audio_bytes, ext = await download_track_audio(source, track_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Şarkı indirilemedi: {exc}") from exc

        if not lrc_text:
            lrc_text = await fetch_best_lyrics_text(artist, title, duration)

        base_name = sanitize_filename(f"{artist} - {title}" if artist and artist != "Bilinmeyen" else title)
        return base_name, audio_bytes, ext, lrc_text

    @router.post("/download/bundle")
    async def download_bundle(payload: dict[str, Any]):
        """Şarkıyı ve varsa .lrc söz dosyasını tek bir ZIP paketi olarak indirir."""
        base_name, audio_bytes, ext, lrc_text = await _prepare_track_bundle(payload)

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_STORED) as zf:
            zf.writestr(f"{base_name}.{ext}", audio_bytes)
            if lrc_text:
                zf.writestr(f"{base_name}.lrc", lrc_text.encode("utf-8"))

        zip_bytes = buf.getvalue()
        ascii_fallback = base_name.encode("ascii", "ignore").decode("ascii").strip() or "music-track"
        encoded_name = quote(f"{base_name}.zip")
        return Response(
            content=zip_bytes,
            media_type="application/zip",
            headers={
                "Content-Disposition": f'attachment; filename="{ascii_fallback}.zip"; filename*=UTF-8\'\'{encoded_name}',
                "X-Has-Lyrics": "1" if lrc_text else "0",
                "Access-Control-Expose-Headers": "X-Has-Lyrics, Content-Disposition",
            },
        )

    @router.post("/download/save-local")
    async def download_save_local(payload: dict[str, Any]):
        """PC masaüstü uygulaması için şarkıyı ve .lrc sözünü doğrudan Müzik\\MusicVisualizer klasörüne kaydeder."""
        base_name, audio_bytes, ext, lrc_text = await _prepare_track_bundle(payload)
        target_dir = _default_downloads_dir()

        audio_path = target_dir / f"{base_name}.{ext}"
        audio_path.write_bytes(audio_bytes)

        lrc_path_str = None
        if lrc_text:
            lrc_path = target_dir / f"{base_name}.lrc"
            lrc_path.write_text(lrc_text, encoding="utf-8")
            lrc_path_str = str(lrc_path)

        return {
            "saved_dir": str(target_dir),
            "audio_file": audio_path.name,
            "lrc_file": f"{base_name}.lrc" if lrc_path_str else None,
            "has_lyrics": bool(lrc_path_str),
        }

    # ------------------------------------------------------------------
    # LRCLIB Şarkı Sözü Proxy'si
    # ------------------------------------------------------------------
    @router.get("/lrclib/{endpoint_path:path}")
    async def lrclib_proxy(endpoint_path: str, request: Request):
        query = request.url.query
        upstream_url = f"{LRCLIB_API}/{endpoint_path}"
        if query:
            upstream_url = f"{upstream_url}?{query}"

        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
                upstream = await client.get(upstream_url, headers=headers)
            return Response(
                content=upstream.content,
                status_code=upstream.status_code,
                media_type="application/json; charset=utf-8",
            )
        except httpx.HTTPError as exc:
            return JSONResponse(
                status_code=502,
                content={"error": f"LRCLIB bağlantı hatası: {exc}"},
            )

    return router
