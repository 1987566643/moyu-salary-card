"""Lightweight synthesized headphone-friendly coin & wooden-fish sound effects."""

from __future__ import annotations

import io
import math
from pathlib import Path
import struct
import sys
import tempfile
import wave

if sys.platform == "win32":
    import winsound
else:  # pragma: no cover
    winsound = None  # type: ignore[assignment]


def _build_wav_bytes(samples: list[float], sample_rate: int = 22050) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        pcm = bytearray()
        for sample in samples:
            clamped = max(-1.0, min(1.0, sample))
            pcm.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(bytes(pcm))
    return buf.getvalue()


def synthesize_coin_wav(sample_rate: int = 22050) -> bytes:
    """Synthesize a crisp, gentle dual-harmonic coin 'ding' (~160ms)."""
    duration = 0.16
    total = int(sample_rate * duration)
    attack = max(1, int(sample_rate * 0.004))
    samples: list[float] = []
    for i in range(total):
        t = i / sample_rate
        env = min(1.0, i / attack) * math.exp(-t * 24.0)
        tone = 0.65 * math.sin(2.0 * math.pi * 1760.0 * t) + 0.35 * math.sin(
            2.0 * math.pi * 2637.0 * t
        )
        samples.append(0.42 * env * tone)
    return _build_wav_bytes(samples, sample_rate)


def synthesize_muyu_wav(sample_rate: int = 22050) -> bytes:
    """Synthesize a warm hollow wooden-fish 'tok' (~120ms)."""
    duration = 0.12
    total = int(sample_rate * duration)
    attack = max(1, int(sample_rate * 0.003))
    samples: list[float] = []
    for i in range(total):
        t = i / sample_rate
        env = min(1.0, i / attack) * math.exp(-t * 32.0)
        # Pitch drops slightly over the first 25ms for a hollow wooden knock
        freq = 440.0 + 140.0 * math.exp(-t * 95.0)
        tone = 0.72 * math.sin(2.0 * math.pi * freq * t) + 0.28 * math.sin(
            2.0 * math.pi * (freq * 2.02) * t
        )
        samples.append(0.48 * env * tone)
    return _build_wav_bytes(samples, sample_rate)


class SoundPlayer:
    """Plays cached WAV sound effects asynchronously on Windows.

    Note: Windows `winsound.PlaySound` raises `RuntimeError` if `SND_MEMORY`
    is combined with `SND_ASYNC`, so synthesized WAVs are cached to temp files
    and played via `SND_FILENAME | SND_ASYNC`.
    """

    def __init__(self, cache_dir: Path | None = None) -> None:
        self._coin_wav: bytes = synthesize_coin_wav()
        self._muyu_wav: bytes = synthesize_muyu_wav()
        self._cache_dir: Path = cache_dir or (Path(tempfile.gettempdir()) / "MoyuSalaryCard" / "sfx")
        self._coin_path: Path | None = self._ensure_wav_file("coin_v2.wav", self._coin_wav)
        self._muyu_path: Path | None = self._ensure_wav_file("muyu_v2.wav", self._muyu_wav)

    @property
    def coin_wav(self) -> bytes:
        return self._coin_wav

    @property
    def muyu_wav(self) -> bytes:
        return self._muyu_wav

    def _ensure_wav_file(self, filename: str, data: bytes) -> Path | None:
        try:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
            path = self._cache_dir / filename
            if not path.is_file() or path.read_bytes() != data:
                path.write_bytes(data)
            return path
        except OSError:
            return None

    def _play_cached(self, path: Path | None, fallback_filename: str, data: bytes) -> None:
        if winsound is None:
            return
        target = path if (path is not None and path.is_file()) else self._ensure_wav_file(fallback_filename, data)
        if target is None:
            return
        try:
            winsound.PlaySound(
                str(target),
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT,
            )
        except Exception:
            pass

    def play_coin(self) -> None:
        self._play_cached(self._coin_path, "coin_v2.wav", self._coin_wav)

    def play_muyu(self) -> None:
        self._play_cached(self._muyu_path, "muyu_v2.wav", self._muyu_wav)

    def play_for_style(self, stage_style: str) -> None:
        if stage_style == "muyu":
            self.play_muyu()
        else:
            self.play_coin()
