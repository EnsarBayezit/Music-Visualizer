"""Music Visualizer — YouTube (yt-dlp) & Audius Müzik Arama ve Ses Akış Servisi."""

from __future__ import annotations

import asyncio
import re
import threading
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx
import yt_dlp

AUDIUS_API = "https://api.audius.co/v1"
LRCLIB_API = "https://lrclib.net/api"
LRCLIB_UA = "MusicVisualizer/2.2 (https://lrclib.net)"
VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")
TITLE_SPLIT_RE = re.compile(r"\s+[-–—]\s+")
INVALID_FILENAME_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')

STREAM_CACHE_TTL = 1800.0  # 30 dakika


@dataclass
class ResolvedStream:
    url: str
    mime_type: str
    headers: dict[str, str]
    content_length: int | None
    expires_at: float


_stream_cache: dict[str, ResolvedStream] = {}
_cache_lock = threading.Lock()
_video_locks: dict[str, threading.Lock] = {}


def _get_video_lock(video_id: str) -> threading.Lock:
    with _cache_lock:
        lock = _video_locks.get(video_id)
        if lock is None:
            lock = threading.Lock()
            _video_locks[video_id] = lock
        return lock


def _clean_channel(name: str | None) -> str:
    if not name:
        return ""
    cleaned = re.sub(r"\s*-\s*Topic$", "", name, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*(Official|VEVO)$", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def _parse_artist_title(raw_title: str, channel: str) -> tuple[str, str]:
    title = (raw_title or "Bilinmeyen").strip()
    clean_ch = _clean_channel(channel)
    parts = TITLE_SPLIT_RE.split(title, maxsplit=1)
    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
        left, right = parts[0].strip(), parts[1].strip()
        if len(left) <= 55:
            return left, right
    return clean_ch or "Bilinmeyen", title


def _ext_to_mime(ext: str | None, acodec: str | None = None) -> str:
    e = (ext or "").lower()
    if e in ("m4a", "mp4"):
        return "audio/mp4"
    if e == "webm":
        return "audio/webm"
    if e in ("ogg", "opus"):
        return "audio/ogg"
    if e == "mp3":
        return "audio/mpeg"
    if acodec and "mp4a" in acodec.lower():
        return "audio/mp4"
    return "audio/mp4"


def _search_youtube_sync(query: str, limit: int = 18) -> list[dict[str, Any]]:
    ydl_opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "ignoreerrors": True,
        "noplaylist": True,
    }
    search_target = f"ytsearch{limit}:{query}"
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(search_target, download=False)

    entries = (info or {}).get("entries") or []
    results: list[dict[str, Any]] = []
    seen: set[str] = set()

    for entry in entries:
        if not isinstance(entry, dict):
            continue
        vid = str(entry.get("id") or "").strip()
        if not vid or vid in seen or not VIDEO_ID_RE.match(vid):
            continue
        if entry.get("live_status") == "is_live":
            continue
        duration = int(entry.get("duration") or 0)
        # Canlı yayın veya kanal girişlerini ele
        if duration <= 0:
            continue

        seen.add(vid)
        raw_title = str(entry.get("title") or "Bilinmeyen")
        channel = str(entry.get("channel") or entry.get("uploader") or "")
        artist, title = _parse_artist_title(raw_title, channel)
        thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"

        results.append(
            {
                "source": "youtube",
                "id": vid,
                "title": title,
                "artist": artist,
                "duration": duration,
                "streamUrl": f"/api/stream/yt/{vid}",
                "coverUrl": f"/api/cover?url={quote(thumb, safe='')}",
            }
        )
    return results


async def search_youtube(query: str, limit: int = 18) -> list[dict[str, Any]]:
    return await asyncio.to_thread(_search_youtube_sync, query, limit)


async def search_audius(query: str, limit: int = 15) -> list[dict[str, Any]]:
    url = f"{AUDIUS_API}/tracks/search"
    params = {"query": query, "app_name": "MusicVisualizer"}
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        payload = resp.json()

    items = [it for it in (payload.get("data") or []) if it.get("is_streamable") is not False][:limit]
    results: list[dict[str, Any]] = []
    for it in items:
        art = it.get("artwork") or {}
        cover = art.get("480x480") or art.get("1000x1000") or art.get("150x150")
        tid = str(it.get("id") or "")
        if not tid:
            continue
        results.append(
            {
                "source": "audius",
                "id": tid,
                "title": it.get("title") or "Bilinmeyen",
                "artist": (it.get("user") or {}).get("name") or "Bilinmeyen",
                "duration": int(it.get("duration") or 0),
                "streamUrl": f"{AUDIUS_API}/tracks/{tid}/stream?app_name=MusicVisualizer",
                "coverUrl": cover,
            }
        )
    return results


def _resolve_youtube_audio_sync(video_id: str, force_refresh: bool = False) -> ResolvedStream:
    if not VIDEO_ID_RE.match(video_id):
        raise ValueError("Geçersiz video kimliği")

    now = time.monotonic()
    if not force_refresh:
        with _cache_lock:
            cached = _stream_cache.get(video_id)
            if cached and cached.expires_at > now:
                return cached

    lock = _get_video_lock(video_id)
    with lock:
        now = time.monotonic()
        if not force_refresh:
            with _cache_lock:
                cached = _stream_cache.get(video_id)
                if cached and cached.expires_at > now:
                    return cached

        ydl_opts: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": True,
            # m4a (AAC) hem Windows WebView2 hem iPhone Safari hem Android Chrome'da yerel çalar
            "format": "bestaudio[ext=m4a]/bestaudio[acodec^=mp4a]/bestaudio[ext=webm]/bestaudio/best",
        }
        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(watch_url, download=False)

        if not info:
            raise RuntimeError("Video bilgisi alınamadı")

        direct_url = info.get("url")
        ext = info.get("ext")
        acodec = info.get("acodec")
        filesize = info.get("filesize") or info.get("filesize_approx")
        http_headers = dict(info.get("http_headers") or {})

        if not direct_url:
            # Bazı durumlarda formats listesinden seçmek gerekir
            formats = [
                f for f in (info.get("formats") or [])
                if f.get("url") and f.get("acodec") not in (None, "none")
            ]
            if not formats:
                raise RuntimeError("Ses akışı bulunamadı")
            m4a = [f for f in formats if f.get("ext") == "m4a" and f.get("vcodec") in (None, "none")]
            audio_only = [f for f in formats if f.get("vcodec") in (None, "none")]
            chosen = (m4a or audio_only or formats)[-1]
            direct_url = chosen["url"]
            ext = chosen.get("ext")
            acodec = chosen.get("acodec")
            filesize = chosen.get("filesize") or chosen.get("filesize_approx")
            http_headers = dict(chosen.get("http_headers") or http_headers)

        resolved = ResolvedStream(
            url=direct_url,
            mime_type=_ext_to_mime(ext, acodec),
            headers=http_headers,
            content_length=int(filesize) if filesize else None,
            expires_at=time.monotonic() + STREAM_CACHE_TTL,
        )
        with _cache_lock:
            _stream_cache[video_id] = resolved
        return resolved


async def resolve_youtube_audio(video_id: str, force_refresh: bool = False) -> ResolvedStream:
    return await asyncio.to_thread(_resolve_youtube_audio_sync, video_id, force_refresh)


def invalidate_stream_cache(video_id: str) -> None:
    with _cache_lock:
        _stream_cache.pop(video_id, None)


def sanitize_filename(name: str, fallback: str = "sarki") -> str:
    cleaned = INVALID_FILENAME_RE.sub(" ", str(name or "")).strip(" .")
    cleaned = re.sub(r"\s{2,}", " ", cleaned)
    if not cleaned:
        return fallback
    return cleaned[:120].strip(" .") or fallback


def _mime_to_ext(mime: str | None, fallback: str = "m4a") -> str:
    m = (mime or "").lower()
    if "mpeg" in m or "mp3" in m:
        return "mp3"
    if "mp4" in m or "m4a" in m:
        return "m4a"
    if "webm" in m:
        return "webm"
    if "ogg" in m or "opus" in m:
        return "ogg"
    if "wav" in m:
        return "wav"
    return fallback


async def download_track_audio(source: str, track_id: str) -> tuple[bytes, str]:
    """Verilen şarkının tam ses dosyasını (bytes, uzantı) olarak indirir."""
    src = (source or "").strip().lower()
    tid = str(track_id or "").strip()

    if src == "youtube":
        resolved = await resolve_youtube_audio(tid)
        headers = {
            "User-Agent": resolved.headers.get(
                "User-Agent",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            )
        }
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=180.0), follow_redirects=True) as client:
            resp = await client.get(resolved.url, headers=headers)
            if resp.status_code in (403, 404, 410):
                invalidate_stream_cache(tid)
                resolved = await resolve_youtube_audio(tid, force_refresh=True)
                resp = await client.get(resolved.url, headers=headers)
            resp.raise_for_status()
            ext = _mime_to_ext(resp.headers.get("content-type") or resolved.mime_type, "m4a")
            return resp.content, ext

    if src == "audius":
        if not tid or not re.match(r"^[A-Za-z0-9_-]{1,64}$", tid):
            raise ValueError("Geçersiz Audius parça kimliği")
        url = f"{AUDIUS_API}/tracks/{tid}/stream?app_name=MusicVisualizer"
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, read=180.0), follow_redirects=True) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            ext = _mime_to_ext(resp.headers.get("content-type"), "mp3")
            return resp.content, ext

    raise ValueError(f"Desteklenmeyen indirme kaynağı: {src}")


def _clean_for_lyrics(text: str) -> str:
    s = re.sub(
        r"\([^)]*(official|lyric|audio|video|hd|4k|feat\.?|ft\.?|remix|live|acoustic|visualizer|music video)[^)]*\)",
        "",
        str(text or ""),
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\[[^\]]*\]", "", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


async def fetch_best_lyrics_text(artist: str, title: str, duration: int = 0) -> str:
    """LRCLIB üzerinden en iyi senkronize (.lrc) veya düz şarkı sözünü çeker."""
    clean_artist = _clean_for_lyrics(artist)
    clean_title = _clean_for_lyrics(title)
    headers = {"User-Agent": LRCLIB_UA, "Accept": "application/json"}

    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            if clean_artist and clean_title and duration > 10:
                r = await client.get(
                    f"{LRCLIB_API}/get",
                    params={
                        "artist_name": clean_artist,
                        "track_name": clean_title,
                        "duration": int(duration),
                    },
                    headers=headers,
                )
                if r.status_code == 200:
                    data = r.json()
                    if data.get("syncedLyrics"):
                        return str(data["syncedLyrics"]).strip()
                    if data.get("plainLyrics"):
                        return str(data["plainLyrics"]).strip()

            queries = [f"{clean_artist} {clean_title}".strip(), clean_title]
            plain_fallback = ""
            for q in dict.fromkeys(x for x in queries if x):
                r = await client.get(f"{LRCLIB_API}/search", params={"q": q}, headers=headers)
                if r.status_code != 200:
                    continue
                items = r.json() or []
                for it in items:
                    if it.get("syncedLyrics"):
                        return str(it["syncedLyrics"]).strip()
                    if not plain_fallback and it.get("plainLyrics"):
                        plain_fallback = str(it["plainLyrics"]).strip()
            return plain_fallback
    except Exception:
        return ""
