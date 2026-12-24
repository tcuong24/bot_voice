"""Sinh audio demo cho tất cả giọng trong dự án với cùng một đoạn văn bản.

Chạy từ thư mục gốc:  .venv\\Scripts\\python.exe demo\\generate.py
Thêm --force để sinh lại các file đã có.
"""
import asyncio
import json
import sys
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DEMO_DIR.parent))
sys.stdout.reconfigure(encoding="utf-8")

import soundfile as sf

import app as studio
from multilingual_engine import generate_multilingual_speech

TEXT = (
    "Chủ sóp hay ây-giần-xi đang quản lý nhiều phan-pết? Với Ép Bi Ô-tô-mây-tơ Prô, "
    "bạn đăng bài cho cả loạt pết và trả lời mọi tin nhắn ở một nơi. "
    "Phần mềm giãn cách thao tác, giảm rủi ro bị Phây-búc chặn."
)

AUDIO_DIR = DEMO_DIR / "static" / "audio"
MANIFEST = DEMO_DIR / "static" / "voices.json"


def group_of(voice):
    if voice.get("is_international"):
        return "intl"
    return "clone" if voice.get("is_clone") else "preset"


async def synthesize(voice, wav_path):
    if voice.get("is_international"):
        await generate_multilingual_speech(
            text=TEXT, voice_id=voice["id"], output_path=str(wav_path), generate_srt=False
        )
    else:
        clone = voice.get("is_clone")
        studio.get_cloner().generate(
            gen_text=TEXT,
            voice_id=None if clone else voice["id"],
            ref_audio_path=voice["audio_path"] if clone else None,
            output_path=str(wav_path),
            generate_srt=False,
        )


async def main(force):
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    voices = list(studio.get_all_voices().values())
    entries = []

    for index, voice in enumerate(voices, 1):
        # Tên file theo thứ tự để URL không chứa dấu tiếng Việt
        slug = f"v{index:02d}"
        mp3_path = AUDIO_DIR / f"{slug}.mp3"
        entry = {
            "id": voice["id"],
            "name": voice["name"],
            "gender": voice.get("gender", ""),
            "description": voice.get("description", ""),
            "language": voice.get("region", "") if voice.get("is_international") else "Tiếng Việt",
            "group": group_of(voice),
            "audio": None,
            "duration": 0,
        }
        try:
            if force or not mp3_path.exists():
                wav_path = AUDIO_DIR / f"{slug}.wav"
                await synthesize(voice, wav_path)
                data, rate = sf.read(str(wav_path), dtype="float32")
                sf.write(str(mp3_path), data, rate, format="MP3")
                wav_path.unlink()
            entry["audio"] = f"audio/{slug}.mp3"
            entry["duration"] = round(sf.info(str(mp3_path)).duration, 1)
            print(f"[{index}/{len(voices)}] OK   {voice['name']} ({entry['duration']}s)", flush=True)
        except Exception as exc:
            for leftover in AUDIO_DIR.glob(f"{slug}.*"):
                leftover.unlink()
            print(f"[{index}/{len(voices)}] LỖI  {voice['name']}: {exc}", flush=True)
        entries.append(entry)
        MANIFEST.write_text(
            json.dumps({"text": TEXT, "voices": entries}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    asyncio.run(main("--force" in sys.argv))
