"""Music Visualizer — Terminal Penceresiz Masaüstü Uygulaması.

Arka planda FastAPI sunucusunu 0.0.0.0 üzerinde başlatır (böylece aynı Wi-Fi
ağındaki telefonlar da bağlanabilir) ve PC'de Spotify benzeri kendi yerel
uygulama penceresini (Edge WebView2 / pywebview) açar.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import uvicorn
import webview

from backend.app import DEFAULT_PORT, create_app, find_available_port

LOG_FILE = BASE_DIR / "music_visualizer.log"
APPDATA_DIR = BASE_DIR / ".appdata"


def configure_logging() -> None:
    logging.basicConfig(
        filename=str(LOG_FILE),
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )


def wait_for_server(port: int, timeout: float = 10.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.25)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.1)
    return False


class DesktopBridge:
    """Ön yüzün masaüstü penceresini (gerçek çerçevesiz tam ekran vb.) yönetmesi için köprü."""

    def __init__(self) -> None:
        self._window = None
        self._is_fullscreen = False

    def _attach(self, window) -> None:
        self._window = window

    def set_fullscreen(self, enabled: bool) -> bool:
        if self._window is None:
            return False
        want = bool(enabled)
        if want != self._is_fullscreen:
            try:
                self._window.toggle_fullscreen()
                self._is_fullscreen = want
            except Exception:
                logging.exception("Tam ekran geçişi sırasında hata oluştu.")
        return self._is_fullscreen

    def toggle_fullscreen(self) -> bool:
        return self.set_fullscreen(not self._is_fullscreen)

    def is_fullscreen(self) -> bool:
        return self._is_fullscreen

    def open_folder(self, folder_path: str) -> bool:
        try:
            target = Path(folder_path).resolve()
            if target.exists() and target.is_dir():
                os.startfile(str(target))
                return True
        except Exception:
            logging.exception("Klasör açılamadı: %s", folder_path)
        return False


class BackgroundFastAPI:
    def __init__(self, port: int) -> None:
        self.port = port
        self.app = create_app(port=port)
        self.config = uvicorn.Config(
            self.app,
            host="0.0.0.0",
            port=port,
            log_level="warning",
            access_log=False,
        )
        self.server = uvicorn.Server(self.config)
        self.server.install_signal_handlers = lambda: None
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def start(self) -> None:
        self.thread.start()

    def stop(self) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=3.0)


def main() -> None:
    configure_logging()
    APPDATA_DIR.mkdir(parents=True, exist_ok=True)

    port = find_available_port(DEFAULT_PORT)
    backend = BackgroundFastAPI(port=port)
    backend.start()

    if not wait_for_server(port):
        logging.error("FastAPI sunucusu port %s üzerinde başlatılamadı.", port)
        sys.exit(1)

    logging.info("Music Visualizer masaüstü uygulaması başlatıldı (port=%s).", port)

    bridge = DesktopBridge()
    window = webview.create_window(
        title="Music Visualizer",
        url=f"http://127.0.0.1:{port}/",
        js_api=bridge,
        width=1280,
        height=820,
        min_size=(420, 640),
        background_color="#0d0d0f",
        text_select=True,
    )
    bridge._attach(window)

    webview.settings["ALLOW_DOWNLOADS"] = True
    try:
        webview.start(
            gui="edgechromium",
            private_mode=False,
            storage_path=str(APPDATA_DIR),
        )
    except Exception:
        logging.exception("WebView başlatılırken hata oluştu, varsayılan motor deneniyor.")
        webview.start(private_mode=False, storage_path=str(APPDATA_DIR))
    finally:
        backend.stop()
        logging.info("Music Visualizer kapatıldı.")


if __name__ == "__main__":
    main()
