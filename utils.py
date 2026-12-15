import json
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3
import asyncio
import os
from pathlib import Path
from mutagen import File
import base64
import mimetypes
from rapidfuzz import fuzz, process
import sys
import time
from yt_dlp import YoutubeDL
import subprocess
import concurrent.futures
from logger import setup_logger
from config import LOCAL_DIR

log = setup_logger("utils")


async def search(text):
    """шукає перші 5 результатів за текстом та повертає дані разом із прев'ю"""

    if text.startswith("/"):
        return fuzzy_search_music(text[1:], scan_audio_files(LOCAL_DIR))

    ydl_opts = {
        "format": "bestaudio/best",
        "extract_flat": True,
        "quiet": True,
    }

    def find():
        with YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(f"ytsearch5:{text}", download=False)

                if not info or "entries" not in info:
                    return []

                results = []
                for entry in info["entries"]:
                    thumbnail = entry.get("thumbnail")
                    if not thumbnail and entry.get("thumbnails"):
                        thumbnail = entry["thumbnails"][-1].get("url")

                    results.append(
                        {
                            "title": entry.get("title"),
                            "url": entry.get("url")
                            if entry.get("url")
                            else f"https://www.youtube.com/watch?v={entry.get('id')}",
                            "duration": entry.get("duration"),
                            "thumbnail": thumbnail,
                        }
                    )

                return results

            except Exception as e:
                log.error(f"Помилка пошуку: {e}")
                return []

    return await asyncio.to_thread(find)


scan_cache = {}


def scan_audio_files(directory: str):
    """Сканує директорію та збирає метадані з аудіофайлів."""
    audio_extensions = {".mp3", ".flac", ".m4a", ".ogg", ".wav", ".opus"}
    music_data = []
    now = int(time.time())

    for file_path in Path(directory).rglob("*"):
        if file_path.suffix.lower() in audio_extensions:
            try:
                if file_path in scan_cache:
                    data = scan_cache[file_path]
                    data["time"] = now
                    music_data.append(data)
                    continue

                audio = File(file_path, easy=True)
                if audio is not None:
                    artist = audio.get("artist", ["Unknown Artist"])[0]
                    title = audio.get("title", [file_path.stem])[0]
                    album = audio.get("album", ["Unknown Album"])[0]

                    display_name = f"{artist} - {title} ({album})"
                    data = {
                        "path": str(file_path),
                        "artist": artist,
                        "title": title,
                        "album": album,
                        "display_name": display_name,
                        "time": now,
                    }
                    music_data.append(data)
                    scan_cache[file_path] = data
            except Exception as e:
                log.error(f"Помилка читання файлу {file_path.name}", exc_info=e)

    expired_keys = [k for k, v in scan_cache.items() if now - v["time"] > 10]
    for k in expired_keys:
        del scan_cache[k]

    return music_data


def fuzzy_search_music(query: str, music_data: list, limit: int = 5):
    """Виконує нечіткий пошук за зібраними метаданими."""
    if not music_data:
        return []

    choices = {item["display_name"].lower(): item for item in music_data}

    results = process.extract(
        query, choices.keys(), scorer=fuzz.partial_ratio, limit=limit
    )

    search_results = []
    for match_text, score, key in results:
        item = choices[match_text].copy()
        item["score"] = round(score, 1)
        search_results.append(item)

    edited_result = []

    for r in search_results:
        duration, picture = extract_media_info(r["path"])

        edited_result.append(
            {
                "title": r["display_name"],
                "url": r["path"],
                "duration": duration,
                "thumbnail": picture,
            }
        )
    return edited_result


def extract_media_info(
    file_path: str,
    default_cover: str = "tumbnail.png",
    as_data_uri: bool = True,
) -> tuple[float | None, str | None]:
    audio = File(file_path)
    if audio is None:
        raise ValueError(f"unsupported or bad file: {file_path}")

    duration = getattr(audio.info, "length", None)

    cover_bytes: bytes | None = None
    cover_mime: str = "image/jpeg"

    if isinstance(audio, ID3) or (
        audio.tags is not None and hasattr(audio.tags, "getall")
    ):
        tags = audio if isinstance(audio, ID3) else audio.tags
        apics = tags.getall("APIC")
        if apics:
            apic = apics[0]
            cover_bytes = apic.data
            if getattr(apic, "mime", None):
                cover_mime = apic.mime

    if cover_bytes:
        b64 = base64.b64encode(cover_bytes).decode("ascii")
        return duration, (f"data:{cover_mime};base64,{b64}" if as_data_uri else b64)

    fallback_path = Path(default_cover)
    if fallback_path.exists():
        fallback_bytes = fallback_path.read_bytes()
        mime = mimetypes.guess_type(fallback_path.name)[0] or "image/png"
        b64 = base64.b64encode(fallback_bytes).decode("ascii")
        return duration, (f"data:{mime};base64,{b64}" if as_data_uri else b64)

    return duration, None


async def is_playlist(url):
    """Перевіряє, чи є посилання плейлистом, без важких операцій"""
    ydl_opts = {
        "quiet": True,
        "extract_flat": True,
        "no_warnings": True,
        "simulate": True,
    }

    def check():
        with YoutubeDL(ydl_opts) as ydl:
            try:
                info = ydl.extract_info(url, download=False)
                return (
                    info.get("_type") == "playlist"
                    or "entries" in info
                    or "playlist?list=" in info.get("url")
                )
            except Exception:
                return False

    return await asyncio.to_thread(check)


def sync_worker(url, queue, loop):
    """
    Працює в окремому потоці. Потоково читає stdout yt-dlp
    і безпечно перекидає рядки в асинхронну чергу.
    """
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"

    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--flat-playlist",
        "--no-warnings",
        "--lazy-playlist",
        "--quiet",
        "--print",
        "url",
        url,
    ]

    process = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env=env
    )

    for line in process.stdout:
        link = line.strip()
        if link == "NA":
            loop.call_soon_threadsafe(queue.put_nowait, url)
            break
        if link:
            loop.call_soon_threadsafe(queue.put_nowait, link)

    process.wait()
    loop.call_soon_threadsafe(queue.put_nowait, None)


async def stream_links_async(url):
    """
    Справжній асинхронний генератор.
    Видає лінки одразу, як тільки yt-dlp виплюне їх у stdout.
    """
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
    loop.run_in_executor(executor, sync_worker, url, queue, loop)

    try:
        while True:
            link = await queue.get()

            if link is None:
                break

            yield link
    finally:
        executor.shutdown(wait=False)


cache = {}


async def fetch_metadata(url):
    """Повертає метадані асинхронно"""
    if url.endswith(".mp3"):
        try:
            audio = EasyID3(url)
            return {
                "title": audio.get("title", ["Unknown"])[0],
                "artist": audio.get("artist", ["Unknown"])[0],
            }
        except:
            return {"title": "Unknown File", "artist": ["Unknown"]}
    else:
        now = int(time.time())

        if url in cache:
            expired_keys = [k for k, v in cache.items() if now - v["time"] > 3600]
            for k in expired_keys:
                del cache[k]

            if url in cache:
                u = cache[url]
                return {"title": u["title"], "artist": u["artist"]}
        process = await asyncio.create_subprocess_exec(
            sys.executable,
            "-m",
            "yt_dlp",
            "-J",
            url,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, _ = await process.communicate()
        data = json.loads(stdout.decode())
        if data is None:
            return None
        cache[url] = {
            "title": data.get("title"),
            "artist": data.get("uploader", "Unknown"),
            "time": int(time.time()),
        }
        u = cache[url]
        return {"title": u["title"], "artist": u["artist"]}
