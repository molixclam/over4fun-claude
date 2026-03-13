"""
FDA Terminal Web UI - WebSocket Server
Copia questo file in C:\Over4Funv2\Over4Fun_22_Dec_2025\
e avvialo con: python terminal_server.py
"""
import asyncio
import json
import os
import sys
import struct
import signal
import logging
import subprocess
import threading
from pathlib import Path

import websockets

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger(__name__)

HOST = "0.0.0.0"
PORT = 8765
# Cartella di lavoro di default: la stessa del server
WORK_DIR = str(Path(__file__).parent)

# ── Windows: usa winpty/conpty ──────────────────────────────────────────────
if sys.platform == "win32":
    import winpty  # pip install pywinpty

    async def handle_client(ws):
        log.info("Client connesso: %s", ws.remote_address)
        shell = os.environ.get("COMSPEC", "cmd.exe")
        proc = winpty.PtyProcess.spawn(
            shell, cwd=WORK_DIR,
            dimensions=(24, 80)
        )

        stop = asyncio.Event()

        def read_loop():
            try:
                while not stop.is_set():
                    data = proc.read(4096)
                    if data:
                        asyncio.run_coroutine_threadsafe(
                            ws.send(data), loop
                        )
            except Exception:
                pass
            asyncio.run_coroutine_threadsafe(stop.set(), loop)

        loop = asyncio.get_event_loop()
        t = threading.Thread(target=read_loop, daemon=True)
        t.start()

        try:
            async for msg in ws:
                obj = json.loads(msg)
                if obj.get("type") == "input":
                    proc.write(obj["data"])
                elif obj.get("type") == "resize":
                    proc.setwinsize(obj["rows"], obj["cols"])
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            stop.set()
            proc.terminate()
            log.info("Client disconnesso")

# ── Linux/macOS: usa pty nativo ─────────────────────────────────────────────
else:
    import pty
    import fcntl
    import termios

    async def handle_client(ws):
        log.info("Client connesso: %s", ws.remote_address)
        shell = os.environ.get("SHELL", "/bin/bash")
        master_fd, slave_fd = pty.openpty()

        env = os.environ.copy()
        env["TERM"] = "xterm-256color"

        proc = subprocess.Popen(
            [shell],
            stdin=slave_fd, stdout=slave_fd, stderr=slave_fd,
            cwd=WORK_DIR,
            env=env,
            close_fds=True,
            preexec_fn=os.setsid,
        )
        os.close(slave_fd)

        loop = asyncio.get_event_loop()
        stop = asyncio.Event()

        def set_winsize(fd, rows, cols):
            size = struct.pack("HHHH", rows, cols, 0, 0)
            fcntl.ioctl(fd, termios.TIOCSWINSZ, size)

        def read_loop():
            try:
                while not stop.is_set():
                    data = os.read(master_fd, 4096)
                    if data:
                        asyncio.run_coroutine_threadsafe(
                            ws.send(data.decode("utf-8", errors="replace")), loop
                        )
            except OSError:
                pass
            asyncio.run_coroutine_threadsafe(stop.set(), loop)

        t = threading.Thread(target=read_loop, daemon=True)
        t.start()

        try:
            async for msg in ws:
                obj = json.loads(msg)
                if obj.get("type") == "input":
                    os.write(master_fd, obj["data"].encode())
                elif obj.get("type") == "resize":
                    set_winsize(master_fd, obj["rows"], obj["cols"])
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            stop.set()
            try:
                os.kill(proc.pid, signal.SIGKILL)
                os.close(master_fd)
            except Exception:
                pass
            log.info("Client disconnesso")


async def main():
    log.info("FDA Terminal Server avviato su ws://%s:%d", HOST, PORT)
    log.info("Cartella di lavoro: %s", WORK_DIR)
    async with websockets.serve(handle_client, HOST, PORT):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
