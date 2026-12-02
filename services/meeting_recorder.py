"""
V.O.R.I.O.N — Ders & Toplantı Kaydedici (Canlı Kayıt + Transkript + Yapılandırılmış Özet)
Mikrofon (ve varsa sistem sesi) kaydını WAV olarak arka planda alır;
durdurulduğunda varsa yerel Whisper veya Gemini 2.5 Flash Ses API'si ile:
  1) Konuşmacı bazlı özet
  2) Yapılacaklar listesi (Action Items)
  3) Sınavda çıkabilecek kritik noktalar
başlıklarını otomatik üretir.
"""

from __future__ import annotations

import threading
import time
import wave
from pathlib import Path
from typing import Any

from app_config import get_app_config_value
from paths import data_path

RECORDINGS_DIR = data_path("recordings")
SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_FRAMES = 1024


class MeetingRecorder:
    def __init__(self):
        self._lock = threading.Lock()
        self._recording = False
        self._frames: list[bytes] = []
        self._started_at: float = 0.0
        self._thread: threading.Thread | None = None
        self._out_path: Path | None = None
        self._last_error: str = ""

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._recording

    @property
    def elapsed_seconds(self) -> int:
        with self._lock:
            if not self._recording or not self._started_at:
                return 0
            return max(0, int(time.time() - self._started_at))

    def start(self, title: str = "Ders_Toplanti") -> dict[str, Any]:
        with self._lock:
            if self._recording:
                return {"ok": False, "error": "Kayıt zaten devam ediyor."}
            self._frames = []
            self._last_error = ""
            self._started_at = time.time()
            RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
            safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in (title or "Kayit"))[:40]
            self._out_path = RECORDINGS_DIR / f"{safe}_{time.strftime('%Y%m%d_%H%M%S')}.wav"
            self._recording = True

        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        return {"ok": True, "path": str(self._out_path), "message": "🎙 Ders/Toplantı kaydı başlatıldı."}

    def _record_loop(self) -> None:
        try:
            import pyaudio
            pa = pyaudio.PyAudio()
            stream = pa.open(
                format=pyaudio.paInt16,
                channels=CHANNELS,
                rate=SAMPLE_RATE,
                input=True,
                frames_per_buffer=CHUNK_FRAMES,
            )
            try:
                while self.is_recording:
                    data = stream.read(CHUNK_FRAMES, exception_on_overflow=False)
                    with self._lock:
                        self._frames.append(data)
            finally:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
                try:
                    pa.terminate()
                except Exception:
                    pass
        except Exception as exc:
            with self._lock:
                self._last_error = str(exc)
                self._recording = False

    def stop(self) -> dict[str, Any]:
        with self._lock:
            if not self._recording and not self._frames:
                return {"ok": False, "error": self._last_error or "Aktif bir kayıt yok."}
            self._recording = False
            dur = max(1, int(time.time() - self._started_at)) if self._started_at else 0
            out_path = self._out_path
            frames = list(self._frames)
            err = self._last_error

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.5)

        if not frames or out_path is None:
            return {"ok": False, "error": err or "Ses verisi kaydedilemedi."}

        try:
            with wave.open(str(out_path), "wb") as wf:
                wf.setnchannels(CHANNELS)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(b"".join(frames))
            return {
                "ok": True,
                "path": str(out_path),
                "duration_sec": dur,
                "message": f"Kayıt durduruldu ({dur} sn) → {out_path.name}",
            }
        except Exception as exc:
            return {"ok": False, "error": f"WAV kaydedilemedi: {exc}"}


def _try_local_whisper(wav_path: Path) -> str:
    """Kuruluysa faster-whisper veya openai-whisper ile yerel transkript üretir."""
    try:
        from faster_whisper import WhisperModel  # type: ignore
        model = WhisperModel("base", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(str(wav_path), language="tr")
        return " ".join(s.text.strip() for s in segs if getattr(s, "text", "").strip()).strip()
    except Exception:
        pass
    try:
        import whisper  # type: ignore
        m = whisper.load_model("base")
        r = m.transcribe(str(wav_path), language="tr")
        return str(r.get("text") or "").strip()
    except Exception:
        pass
    return ""


def analyze_recording(wav_path: str | Path, progress_cb=None) -> dict[str, Any]:
    """Kaydedilen ders/toplantı sesinden konuşmacı bazlı özet, yapılacaklar ve sınav noktalarını çıkarır."""
    p = Path(wav_path)
    if not p.exists():
        return {"ok": False, "error": f"Kayıt dosyası bulunamadı: {p}"}

    def _prog(pct: int, msg: str):
        if callable(progress_cb):
            try:
                progress_cb(pct, msg)
            except Exception:
                pass

    _prog(15, "Ses kaydı işleniyor...")
    local_transcript = _try_local_whisper(p)

    api_key = str(get_app_config_value("gemini_api_key", "") or "").strip()
    if not api_key:
        if local_transcript:
            return {
                "ok": True,
                "transcript": local_transcript,
                "summary": f"## 🎙 Yerel Transkript\n{local_transcript}\n\n*(Yapılandırılmış özet için Gemini API anahtarı gerekir.)*",
            }
        return {"ok": False, "error": "Gemini API anahtarı bulunamadı ve yerel Whisper kurulu değil."}

    prompt = (
        "Sen V.O.R.I.O.N Ders ve Toplantı Asistanısın. Bu ses kaydını (veya transkriptini) Türkçe olarak analiz et "
        "ve kesinlikle aşağıdaki 4 başlık altında temiz Markdown formatında çıktı üret:\n\n"
        "## 🗣️ Konuşmacı Bazlı Özet\n"
        "(Konuşmacıları ayırarak ana fikirleri madde madde özetle)\n\n"
        "## ✅ Yapılacaklar Listesi (Action Items)\n"
        "(Toplantı/dersten çıkan görevler, teslim tarihleri ve sorumlular)\n\n"
        "## 🎯 Sınavda Çıkabilecek Kritik Noktalar\n"
        "(Vurgulanan tanımlar, formüller, kavramlar ve olası soru ipuçları)\n\n"
        "## 📝 Kısa Transkript Özeti\n"
        "(Önemli alıntılar ve zaman akışı)"
    )

    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)
        _prog(45, "Gemini ile transkript ve özet oluşturuluyor...")
        if local_transcript:
            contents = [prompt + "\n\n[TRANSKRİPT]\n" + local_transcript[:40000]]
        else:
            raw = p.read_bytes()
            if len(raw) > 18 * 1024 * 1024:
                return {"ok": False, "error": "Kayıt 18 MB sınırını aştı; daha kısa parçalara bölün veya yerel Whisper kurun."}
            contents = [
                types.Part.from_text(text=prompt),
                types.Part.from_bytes(data=raw, mime_type="audio/wav"),
            ]

        resp = client.models.generate_content(model="models/gemini-2.5-flash", contents=contents)
        text = (getattr(resp, "text", None) or "").strip()
        if not text:
            return {"ok": False, "error": "Model boş yanıt döndürdü."}
        _prog(100, "Ders/Toplantı özeti hazır!")
        return {"ok": True, "summary": text, "transcript": local_transcript, "path": str(p)}
    except Exception as exc:
        return {"ok": False, "error": f"Kayıt analiz hatası: {exc}"}


# Global tekil kaydedici örneği
RECORDER = MeetingRecorder()
