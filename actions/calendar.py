"""
Takvim — Google Calendar Paralel Senkronizasyon + V.O.R.I.O.N Ders & Sınav Programı
Google OAuth bağlıysa doğrudan Google Calendar API v3 üzerinden okur/yazar/siler;
bağlı değilse yerel takvim + ders/sınav programını yönetir ve istenirse Google Calendar'ı açar.
"""

from __future__ import annotations

import datetime
import webbrowser

from services import calendar_service as cal


def get_calendar_events(query: str = "today", limit: int = 10) -> str:
    q = str(query or "today").strip().lower()
    today = datetime.date.today()
    target = today + datetime.timedelta(days=1) if ("tomorrow" in q or "yarın" in q or "yarin" in q) else today
    summary = cal.get_today_schedule_summary(today=target, include_google=True)

    parts: list[str] = []
    if summary.get("university_label"):
        parts.append(f"Üniversite: {summary['university_label']}")
    if summary.get("course_lines"):
        parts.append(f"{summary['day_name']} Dersleri:\n" + "\n".join(summary["course_lines"][:limit]))
    if summary.get("exam_lines"):
        parts.append("Sınav Haftaları:\n" + "\n".join(summary["exam_lines"][:4]))
    if summary.get("event_lines"):
        parts.append("Takvim Etkinlikleri:\n" + "\n".join(summary["event_lines"][:limit]))

    if "week" in q or "hafta" in q or "agenda" in q or "program" in q:
        st = cal.load_schedule()
        if st["courses"]:
            week_lines = [
                f"- {c['day']} {c['start_time']}–{c['end_time']} {c['name']}"
                + (f" (Sınıf: {c['room']})" if c.get("room") else "")
                for c in st["courses"][:20]
            ]
            parts.append("Haftalık Ders Programın:\n" + "\n".join(week_lines))

    if not parts:
        return (
            f"{summary['day_name']} ({target.strftime('%d.%m.%Y')}) için kayıtlı ders veya etkinlik görünmüyor. "
            "Bana 'Her Pazartesi 10:00 M-204 sınıfında Mukavemet dersim var' gibi derslerini veya sınav haftalarını söyleyebilirsin."
        )
    return "\n\n".join(parts)


def add_calendar_event(
    title: str,
    start_iso: str,
    end_iso: str = "",
    notes: str = "",
    location: str = "",
    calendar_name: str = "",
    all_day: bool = False,
) -> str:
    res = cal.add_event_parallel(
        title=title,
        start_iso=start_iso,
        end_iso=end_iso,
        notes=notes,
        location=location,
        all_day=all_day,
    )
    if not res.get("google_synced"):
        # Google OAuth henüz bağlı değilse kullanıcı isterse tek tık ekleyebilsin diye yerel kaydı bildir
        return res["message"]
    return res["message"]


def delete_calendar_event(
    title: str,
    start_iso: str = "",
    calendar_name: str = "",
    delete_all_matches: bool = False,
) -> str:
    res = cal.delete_event_parallel(title=title, delete_all=bool(delete_all_matches))
    if res.get("ok"):
        return res["message"]
    webbrowser.open("https://calendar.google.com")
    return f"'{title}' yerel/bağlı kayıtlarda bulunamadı; Google Takvim tarayıcıda açıldı."
