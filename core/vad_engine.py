"""
V.O.R.I.O.N — Gerçek Ses Aktivite Algılama (VAD: Voice Activity Detection)
Klavye tıklaması, fan uğultusu ve kapı çarpması gibi insan sesi olmayan
gürültüleri eler; yalnızca insan konuşma spektrumunda (300–3400 Hz) ses algılar.
Varsa webrtcvad kullanır; yoksa NumPy spektral formant + ZCR + uyarlamalı
gürültü tabanı (adaptive noise floor) motoruyla sıfır gecikmeli çalışır.
"""

from __future__ import annotations

import math
import time
from typing import Optional

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    import webrtcvad  # type: ignore
except Exception:
    webrtcvad = None  # type: ignore


class VoiceActivityDetector:
    """
    16 kHz / 16-bit mono PCM ses paketlerinde insan sesini gürültüden ayırır.
    - webrtcvad kuruluysa (aggressiveness=2) birincil karar verici olarak kullanılır.
    - Değilse NumPy FFT spektral analiz (300–3400 Hz insan sesi bant oranı +
      sıfır geçiş oranı ZCR + uyarlamalı gürültü tabanı) kullanılır.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        aggressiveness: int = 2,
        min_rms: float = 220.0,
        hangover_sec: float = 0.70,
        onset_frames: int = 2,
    ):
        self.sample_rate = int(sample_rate)
        self.min_rms = float(min_rms)
        self.hangover_sec = float(hangover_sec)
        self.onset_frames = max(1, int(onset_frames))

        self._noise_floor: float = float(min_rms)
        self._last_speech_ts: float = 0.0
        self._consecutive_voice: int = 0
        self._webrtc: Optional[object] = None
        if webrtcvad is not None and self.sample_rate in (8000, 16000, 32000, 48000):
            try:
                self._webrtc = webrtcvad.Vad(max(0, min(3, int(aggressiveness))))
            except Exception:
                self._webrtc = None

    @property
    def backend(self) -> str:
        if self._webrtc is not None:
            return "webrtcvad"
        if np is not None:
            return "spectral_vad"
        return "rms_fallback"

    def _spectral_is_human_speech(self, pcm_bytes: bytes) -> tuple[bool, float]:
        """NumPy FFT ile insan konuşma bandı (300-3400 Hz) + ZCR + enerji analizi."""
        samples = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
        n = samples.size
        if n < 64:
            return False, 0.0

        rms = float(np.sqrt(np.mean(samples * samples)))

        # Uyarlamalı gürültü tabanı (sessiz karelerde yavaşça ortama uyum sağlar)
        if rms < self._noise_floor * 1.4:
            self._noise_floor = 0.94 * self._noise_floor + 0.06 * max(self.min_rms * 0.6, rms)
        threshold = max(self.min_rms, self._noise_floor * 1.85)
        if rms < threshold:
            return False, rms

        # Sıfır geçiş oranı (Zero-Crossing Rate):
        # Çok düşük (<0.015) = fan/uğultu/kapı; çok yüksek (>0.32) = tiz tık/tıslama
        zcr = float(np.mean(samples[:-1] * samples[1:] < 0))
        if zcr < 0.012 or zcr > 0.34:
            return False, rms

        # FFT spektral enerji oranı: insan sesi temel + formant bandı 180–3800 Hz
        win = samples * np.hanning(n)
        mag2 = np.abs(np.fft.rfft(win)) ** 2
        total_energy = float(np.sum(mag2)) + 1e-9
        freqs = np.fft.rfftfreq(n, d=1.0 / self.sample_rate)

        voice_mask = (freqs >= 180.0) & (freqs <= 3800.0)
        voice_ratio = float(np.sum(mag2[voice_mask])) / total_energy

        # Kısa darbeli mekanik sesleri (klavye tıklaması) elemek için tepe/ortalama oranı (crest factor)
        peak = float(np.max(np.abs(samples)))
        crest = peak / (rms + 1e-6)

        is_voice = (voice_ratio >= 0.45) and (crest < 10.5)
        return is_voice, rms

    def _webrtc_is_speech(self, pcm_bytes: bytes) -> bool:
        """PCM bloğunu 20ms (640 byte @16kHz) çerçevelere bölüp webrtcvad ile yoklar."""
        frame_bytes = int(self.sample_rate * 0.02) * 2
        if frame_bytes <= 0 or len(pcm_bytes) < frame_bytes:
            return False
        hits = 0
        total = 0
        for off in range(0, len(pcm_bytes) - frame_bytes + 1, frame_bytes):
            chunk = pcm_bytes[off:off + frame_bytes]
            total += 1
            try:
                if self._webrtc.is_speech(chunk, self.sample_rate):  # type: ignore[union-attr]
                    hits += 1
            except Exception:
                continue
        return total > 0 and (hits / total) >= 0.4

    def is_speech(self, pcm_bytes: bytes, now: float | None = None) -> bool:
        """
        Gelen PCM paketinde insan konuşması olup olmadığını döndürür.
        Başlangıç (onset) ve bitiş (hangover) gecikmesiyle hece kesilmesini önler.
        """
        if not pcm_bytes:
            return False
        ts = time.monotonic() if now is None else float(now)

        detected = False
        if self._webrtc is not None:
            detected = self._webrtc_is_speech(pcm_bytes)
        elif np is not None:
            detected, _ = self._spectral_is_human_speech(pcm_bytes)
        else:
            # Pure-Python son çare (RMS + ZCR ile 50/60 Hz fan uğultusunu ele)
            n = len(pcm_bytes) // 2
            if n > 1:
                import struct
                vals = struct.unpack(f"<{n}h", pcm_bytes[:n * 2])
                rms = math.sqrt(sum(v * v for v in vals) / n)
                if rms >= self.min_rms:
                    crossings = sum(1 for i in range(n - 1) if (vals[i] < 0) != (vals[i + 1] < 0))
                    zcr = crossings / float(n - 1)
                    # 60 Hz sinüs @16kHz -> zcr ≈ 0.0075; insan sesi tipik olarak 0.015–0.34
                    detected = 0.015 <= zcr <= 0.36

        if detected:
            self._consecutive_voice += 1
            if self._consecutive_voice >= self.onset_frames:
                self._last_speech_ts = ts
                return True
            # Onset eşiğine ulaşmadıysa ama zaten konuşma içindeysek devam et
            return (ts - self._last_speech_ts) <= self.hangover_sec
        else:
            self._consecutive_voice = 0
            return (ts - self._last_speech_ts) <= self.hangover_sec

    def reset(self) -> None:
        self._consecutive_voice = 0
        self._last_speech_ts = 0.0
