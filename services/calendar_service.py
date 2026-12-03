"""
V.O.R.I.O.N v3.7 — Google Calendar Paralel Senkronizasyon & Üniversite Ders/Sınav Programı Servisi
- Google Calendar API v3 ile çift yönlü/paralel etkinlik okuma, tekrarlayan ders ekleme ve silme
- Üniversite / Bölüm / Sınıf profili, haftalık ders programı (gün, saat, derslik/sınıf)
- Sınav haftaları (Vize / Final / Bütünleme) takibi
- Proaktif Günlük Özet (Morning Brief) entegrasyonu
"""

from __future__ import annotations

import datetime
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from app_config import get_app_config_value, save_app_config
from paths import data_path

GCAL_API_BASE = "https://www.googleapis.com/calendar/v3"
SCHEDULE_PATH = data_path("memory", "academic_schedule.json")

DAY_NAME_MAP = {
    "pazartesi": (0, "Pazartesi", "MO"),
    "pzt": (0, "Pazartesi", "MO"),
    "monday": (0, "Pazartesi", "MO"),
    "salı": (1, "Salı", "TU"),
    "sali": (1, "Salı", "TU"),
    "tuesday": (1, "Salı", "TU"),
    "çarşamba": (2, "Çarşamba", "WE"),
    "carsamba": (2, "Çarşamba", "WE"),
    "wednesday": (2, "Çarşamba", "WE"),
    "perşembe": (3, "Perşembe", "TH"),
    "persembe": (3, "Perşembe", "TH"),
    "thursday": (3, "Perşembe", "TH"),
    "cuma": (4, "Cuma", "FR"),
    "friday": (4, "Cuma", "FR"),
    "cumartesi": (5, "Cumartesi", "SA"),
    "saturday": (5, "Cumartesi", "SA"),
    "pazar": (6, "Pazar", "SU"),
    "sunday": (6, "Pazar", "SU"),
}

DAY_IDX_TO_TR = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
DAY_IDX_TO_RRULE = ("MO", "TU", "WE", "TH", "FR", "SA", "SU")


def _default_store() -> dict[str, Any]:
    return {
        "profile": {
            "university": "",
            "department": "",
            "grade": "",
            "semester": "",
        },
        "courses": [],
        "exam_weeks": [],
        "events": [],
    }


def load_schedule() -> dict[str, Any]:
    try:
        if SCHEDULE_PATH.exists():
            raw = json.loads(SCHEDULE_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                base = _default_store()
                base["profile"].update(raw.get("profile") or {})
                base["courses"] = list(raw.get("courses") or [])
                base["exam_weeks"] = list(raw.get("exam_weeks") or [])
                base["events"] = list(raw.get("events") or [])
                return base
    except Exception:
        pass
    return _default_store()


def save_schedule(data: dict[str, Any]) -> None:
    SCHEDULE_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = SCHEDULE_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(SCHEDULE_PATH)


def normalize_day(day_str: str) -> tuple[int, str, str] | None:
    clean = str(day_str or "").strip().lower()
    if clean in DAY_NAME_MAP:
        return DAY_NAME_MAP[clean]
    for k, val in DAY_NAME_MAP.items():
        if k in clean:
            return val
    return None


def _get_google_token() -> str:
    try:
        from services import drive_service
        return drive_service._get_drive_token()
    except Exception:
        return str(get_app_config_value("google_drive_access_token", "") or "").strip()


def is_google_calendar_connected() -> bool:
    return bool(_get_google_token() or str(get_app_config_value("google_drive_refresh_token", "") or "").strip())


def _gcal_request(method: str, path: str, body: dict | None = None, params: dict | None = None) -> tuple[bool, Any]:
    tok = _get_google_token()
    if not tok:
        return False, "Google hesabı bağlı değil (Gelişmiş Ayarlar > Google ile Bağlan)."
    url = f"{GCAL_API_BASE}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {tok}",
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "VORION-Calendar/3.7",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return True, (json.loads(raw) if raw.strip() else {})
    except urllib.error.HTTPError as exc:
        err_txt = exc.read().decode("utf-8", errors="replace")[:260]
        return False, f"Google Calendar HTTP {exc.code}: {err_txt}"
    except Exception as exc:
        return False, f"Google Calendar bağlantı hatası: {exc}"


def _next_weekday_date(target_idx: int, base_date: datetime.date | None = None) -> datetime.date:
    today = base_date or datetime.date.today()
    delta = (target_idx - today.weekday()) % 7
    return today + datetime.timedelta(days=delta)


def _normalize_hhmm(raw: str, default: str = "09:00") -> str:
    txt = str(raw or "").strip().replace(".", ":")
    parts = txt.split(":")
    try:
        hh = max(0, min(23, int(parts[0])))
        mm = max(0, min(59, int(parts[1]))) if len(parts) > 1 else 0
        return f"{hh:02d}:{mm:02d}"
    except Exception:
        return default


def _add_minutes_hhmm(hhmm: str, minutes: int = 90) -> str:
    try:
        hh, mm = [int(x) for x in hhmm.split(":")[:2]]
        dt = datetime.datetime(2026, 1, 1, hh, mm) + datetime.timedelta(minutes=minutes)
        return dt.strftime("%H:%M")
    except Exception:
        return "10:30"


# ── Google Calendar API İşlemleri ────────────────────────────────────────────
def google_list_events(days_ahead: int = 1, limit: int = 12, start_date: datetime.date | None = None) -> list[dict[str, Any]]:
    if not _get_google_token():
        return []
    base = start_date or datetime.date.today()
    t_min = datetime.datetime.combine(base, datetime.time.min).isoformat() + "Z"
    t_max = datetime.datetime.combine(base + datetime.timedelta(days=max(1, days_ahead)), datetime.time.max).isoformat() + "Z"
    ok, data = _gcal_request(
        "GET",
        "/calendars/primary/events",
        params={
            "timeMin": t_min,
            "timeMax": t_max,
            "singleEvents": "true",
            "orderBy": "startTime",
            "maxResults": max(1, min(30, int(limit))),
        },
    )
    if not ok or not isinstance(data, dict):
        return []
    out: list[dict[str, Any]] = []
    for it in data.get("items") or []:
        st = (it.get("start") or {}).get("dateTime") or (it.get("start") or {}).get("date") or ""
        en = (it.get("end") or {}).get("dateTime") or (it.get("end") or {}).get("date") or ""
        out.append({
            "id": str(it.get("id") or ""),
            "title": str(it.get("summary") or "Etkinlik"),
            "start": st,
            "end": en,
            "location": str(it.get("location") or ""),
            "notes": str(it.get("description") or ""),
            "source": "google",
        })
    return out


def google_create_event(
    title: str,
    start_iso: str,
    end_iso: str = "",
    location: str = "",
    description: str = "",
    all_day: bool = False,
    recurrence_rrule: str = "",
) -> tuple[bool, str]:
    if not _get_google_token():
        return False, ""
    tz = "Europe/Istanbul"
    body: dict[str, Any] = {
        "summary": title,
        "location": location or "",
        "description": description or "",
    }
    if all_day:
        d_start = str(start_iso)[:10]
        d_end = str(end_iso)[:10] if end_iso else d_start
        try:
            # Google Calendar all-day end date exclusive'dir (+1 gün)
            dt_e = datetime.date.fromisoformat(d_end) + datetime.timedelta(days=1)
            d_end = dt_e.isoformat()
        except Exception:
            pass
        body["start"] = {"date": d_start}
        body["end"] = {"date": d_end}
    else:
        s_clean = str(start_iso).strip().replace(" ", "T")
        if len(s_clean) == 16:
            s_clean += ":00"
        if not end_iso:
            try:
                dt_s = datetime.datetime.fromisoformat(s_clean[:19])
                e_clean = (dt_s + datetime.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S")
            except Exception:
                e_clean = s_clean
        else:
            e_clean = str(end_iso).strip().replace(" ", "T")
            if len(e_clean) == 16:
                e_clean += ":00"
        body["start"] = {"dateTime": s_clean[:19], "timeZone": tz}
        body["end"] = {"dateTime": e_clean[:19], "timeZone": tz}
    if recurrence_rrule:
        body["recurrence"] = [recurrence_rrule]
    ok, resp = _gcal_request("POST", "/calendars/primary/events", body=body)
    if ok and isinstance(resp, dict):
        return True, str(resp.get("id") or "")
    return False, ""


def google_delete_event(event_id: str) -> bool:
    if not event_id or not _get_google_token():
        return False
    ok, _ = _gcal_request("DELETE", f"/calendars/primary/events/{urllib.parse.quote(event_id)}")
    return ok


# ── Üniversite Profili, Haftalık Ders Programı & Sınav Haftaları ─────────────
def set_university_profile(
    university: str,
    department: str = "",
    grade: str = "",
    semester: str = "",
) -> dict[str, Any]:
    st = load_schedule()
    if university:
        st["profile"]["university"] = str(university).strip()
    if department:
        st["profile"]["department"] = str(department).strip()
    if grade:
        st["profile"]["grade"] = str(grade).strip()
    if semester:
        st["profile"]["semester"] = str(semester).strip()
    save_schedule(st)
    p = st["profile"]
    label = " · ".join(x for x in (p["university"], p["department"], p["grade"]) if x)
    return {
        "ok": True,
        "profile": p,
        "message": f"Üniversite profilin kaydedildi: {label}. Ders programını ve sınav haftalarını söylediğinde Google Takvim ve Günlük Özet ile paralel takip edeceğim.",
    }


def get_university_profile() -> dict[str, str]:
    return dict(load_schedule().get("profile") or {})


def add_weekly_course(
    course_name: str,
    day_tr: str,
    start_time: str = "09:00",
    end_time: str = "",
    room: str = "",
    instructor: str = "",
    sync_google: bool = True,
) -> dict[str, Any]:
    name = str(course_name or "").strip()
    norm = normalize_day(day_tr)
    if not name or not norm:
        return {"ok": False, "message": "Ders adı ve geçerli bir gün (örn. Pazartesi) gerekli."}
    day_idx, day_label, rrule_day = norm
    t_start = _normalize_hhmm(start_time, "09:00")
    t_end = _normalize_hhmm(end_time, _add_minutes_hhmm(t_start, 90)) if end_time else _add_minutes_hhmm(t_start, 90)
    room_clean = str(room or "").strip()
    inst_clean = str(instructor or "").strip()

    st = load_schedule()
    # Aynı gün/saatteki aynı dersin tekrarını güncelle
    st["courses"] = [
        c for c in st["courses"]
        if not (str(c.get("name", "")).lower() == name.lower() and int(c.get("day_idx", -1)) == day_idx and c.get("start_time") == t_start)
    ]

    gcal_id = ""
    gcal_synced = False
    if sync_google:
        first_dt = _next_weekday_date(day_idx)
        start_iso = f"{first_dt.isoformat()}T{t_start}:00"
        end_iso = f"{first_dt.isoformat()}T{t_end}:00"
        desc = f"V.O.R.I.O.N Haftalık Ders Programı"
        if room_clean:
            desc += f"\nDerslik / Sınıf: {room_clean}"
        if inst_clean:
            desc += f"\nÖğretim Üyesi: {inst_clean}"
        gcal_synced, gcal_id = google_create_event(
            title=f"📚 {name}",
            start_iso=start_iso,
            end_iso=end_iso,
            location=room_clean,
            description=desc,
            recurrence_rrule=f"RRULE:FREQ=WEEKLY;BYDAY={rrule_day}",
        )

    item = {
        "id": secrets.token_hex(6),
        "name": name,
        "day": day_label,
        "day_idx": day_idx,
        "start_time": t_start,
        "end_time": t_end,
        "room": room_clean,
        "instructor": inst_clean,
        "gcal_event_id": gcal_id,
    }
    st["courses"].append(item)
    st["courses"].sort(key=lambda c: (int(c.get("day_idx", 0)), str(c.get("start_time", "09:00"))))
    save_schedule(st)

    room_part = f" ({room_clean} dersliğinde)" if room_clean else ""
    sync_part = " ve Google Takvim'e haftalık tekrarlayan ders olarak işlendi" if gcal_synced else " (Google Takvim bağlı olduğunda oraya da otomatik aktarılır)"
    return {
        "ok": True,
        "course": item,
        "google_synced": gcal_synced,
        "message": f"Her {day_label} {t_start}–{t_end} {name} dersin{room_part} kaydedildi{sync_part}.",
    }


def remove_weekly_course(course_name: str, day_tr: str = "") -> dict[str, Any]:
    target = str(course_name or "").strip().lower()
    norm = normalize_day(day_tr) if day_tr else None
    st = load_schedule()
    kept = []
    removed = []
    for c in st["courses"]:
        match_name = target in str(c.get("name", "")).lower()
        match_day = (norm is None) or (int(c.get("day_idx", -1)) == norm[0])
        if match_name and match_day:
            removed.append(c)
            if c.get("gcal_event_id"):
                google_delete_event(str(c["gcal_event_id"]))
        else:
            kept.append(c)
    st["courses"] = kept
    save_schedule(st)
    if not removed:
        return {"ok": False, "message": f"'{course_name}' adlı ders programda bulunamadı."}
    return {"ok": True, "removed_count": len(removed), "message": f"{len(removed)} ders kaydı programdan silindi."}


def add_exam_week(
    name: str,
    start_date: str,
    end_date: str = "",
    notes: str = "",
    sync_google: bool = True,
) -> dict[str, Any]:
    clean_name = str(name or "").strip()
    d_start = str(start_date or "").strip()[:10]
    d_end = str(end_date or "").strip()[:10] or d_start
    if not clean_name or len(d_start) < 10:
        return {"ok": False, "message": "Sınav/hafta adı ve başlangıç tarihi (YYYY-AA-GG) gerekli."}
    try:
        datetime.date.fromisoformat(d_start)
        datetime.date.fromisoformat(d_end)
    except Exception:
        return {"ok": False, "message": "Tarih formatı YYYY-AA-GG olmalıdır (örn. 2026-11-09)."}

    gcal_id = ""
    gcal_synced = False
    if sync_google:
        gcal_synced, gcal_id = google_create_event(
            title=f"🎓 {clean_name}",
            start_iso=d_start,
            end_iso=d_end,
            description=str(notes or "V.O.R.I.O.N Sınav Haftası Takibi"),
            all_day=True,
        )

    st = load_schedule()
    st["exam_weeks"] = [e for e in st["exam_weeks"] if str(e.get("name", "")).lower() != clean_name.lower()]
    rec = {
        "id": secrets.token_hex(6),
        "name": clean_name,
        "start_date": d_start,
        "end_date": d_end,
        "notes": str(notes or "").strip(),
        "gcal_event_id": gcal_id,
    }
    st["exam_weeks"].append(rec)
    st["exam_weeks"].sort(key=lambda e: str(e.get("start_date", "")))
    save_schedule(st)

    # Mevcut exam_dates listesiyle de senkronize et
    try:
        ex_list = list(get_app_config_value("exam_dates", []) or [])
        ex_list = [x for x in ex_list if not (isinstance(x, dict) and str(x.get("name", "")).lower() == clean_name.lower())]
        ex_list.append({"name": clean_name, "date": d_start})
        save_app_config({"exam_dates": ex_list})
    except Exception:
        pass

    sync_txt = " ve Google Takvim'e eklendi" if gcal_synced else ""
    range_txt = f"{d_start} – {d_end}" if d_end != d_start else d_start
    return {
        "ok": True,
        "exam_week": rec,
        "google_synced": gcal_synced,
        "message": f"🎓 {clean_name} ({range_txt}) kaydedildi{sync_txt}. Günlük özette geri sayımı otomatik söyleyeceğim.",
    }


def add_event_parallel(
    title: str,
    start_iso: str,
    end_iso: str = "",
    notes: str = "",
    location: str = "",
    all_day: bool = False,
) -> dict[str, Any]:
    gcal_ok, gcal_id = google_create_event(
        title=title,
        start_iso=start_iso,
        end_iso=end_iso,
        location=location,
        description=notes,
        all_day=all_day,
    )
    st = load_schedule()
    rec = {
        "id": secrets.token_hex(6),
        "title": title,
        "start_iso": start_iso,
        "end_iso": end_iso,
        "location": location,
        "notes": notes,
        "all_day": bool(all_day),
        "gcal_event_id": gcal_id,
    }
    st["events"].append(rec)
    st["events"] = st["events"][-120:]
    save_schedule(st)
    return {
        "ok": True,
        "google_synced": gcal_ok,
        "event": rec,
        "message": (
            f"'{title}' etkinliği hem yerel takvime hem Google Takvim'e eklendi."
            if gcal_ok
            else f"'{title}' etkinliği V.O.R.I.O.N takvimine kaydedildi (Google Takvim OAuth bağlandığında otomatik senkron olur)."
        ),
    }


def delete_event_parallel(title: str, delete_all: bool = False) -> dict[str, Any]:
    low = str(title or "").strip().lower()
    st = load_schedule()
    removed = 0
    kept = []
    for ev in st["events"]:
        if low and low in str(ev.get("title", "")).lower() and (delete_all or removed == 0):
            if ev.get("gcal_event_id"):
                google_delete_event(str(ev["gcal_event_id"]))
            removed += 1
        else:
            kept.append(ev)
    st["events"] = kept
    save_schedule(st)
    if removed:
        return {"ok": True, "message": f"'{title}' ile eşleşen {removed} etkinlik silindi."}
    return {"ok": False, "message": f"'{title}' adlı etkinlik bulunamadı."}


def get_today_schedule_summary(today: datetime.date | None = None, include_google: bool = True) -> dict[str, Any]:
    """Bugünkü dersleri (derslik/sınıf dahil), sınav haftalarını ve Google Takvim etkinliklerini derler."""
    cur_date = today or datetime.date.today()
    day_idx = cur_date.weekday()
    st = load_schedule()
    prof = st["profile"]

    # Bugünkü haftalık dersler
    today_courses = [c for c in st["courses"] if int(c.get("day_idx", -1)) == day_idx]
    today_courses.sort(key=lambda c: str(c.get("start_time", "09:00")))

    course_lines: list[str] = []
    for c in today_courses:
        room = str(c.get("room") or "").strip()
        room_txt = f" · Sınıf/Derslik: {room}" if room else ""
        course_lines.append(f"📚 {c.get('start_time', '')}–{c.get('end_time', '')} {c.get('name', '')}{room_txt}")

    # Sınav haftaları kontrolü (aktif sınav haftası + yaklaşanlar)
    exam_lines: list[str] = []
    for ex in st["exam_weeks"]:
        try:
            ds = datetime.date.fromisoformat(str(ex.get("start_date", ""))[:10])
            de = datetime.date.fromisoformat(str(ex.get("end_date") or ex.get("start_date", ""))[:10])
            if ds <= cur_date <= de:
                exam_lines.append(f"🚨 Şu an {ex['name']} içindesin! ({ds.strftime('%d.%m')}–{de.strftime('%d.%m')})")
            elif ds > cur_date:
                days = (ds - cur_date).days
                if days <= 45:
                    exam_lines.append(f"🎓 {ex['name']} için {days} gün kaldı ({ds.strftime('%d.%m')}–{de.strftime('%d.%m')}).")
        except Exception:
            continue

    # Yerel + Google Calendar bugünkü etkinlikler
    today_iso = cur_date.isoformat()
    local_today = [
        ev for ev in st["events"]
        if str(ev.get("start_iso") or "").startswith(today_iso)
    ]
    gcal_events = google_list_events(days_ahead=1, limit=10, start_date=cur_date) if include_google else []

    event_lines: list[str] = []
    seen_titles: set[str] = set()
    for ev in gcal_events:
        t = str(ev.get("title") or "").strip()
        tm = str(ev.get("start") or "")[11:16] if "T" in str(ev.get("start") or "") else "Tüm gün"
        loc = f" · {ev['location']}" if ev.get("location") else ""
        key = f"{t.lower()}|{tm}"
        if key not in seen_titles:
            seen_titles.add(key)
            event_lines.append(f"📅 [Google] {tm} {t}{loc}")
    for ev in local_today:
        t = str(ev.get("title") or "").strip()
        tm = str(ev.get("start_iso") or "")[11:16] if "T" in str(ev.get("start_iso") or "") else "Tüm gün"
        loc = f" · {ev['location']}" if ev.get("location") else ""
        key = f"{t.lower()}|{tm}"
        if key not in seen_titles:
            seen_titles.add(key)
            event_lines.append(f"📅 {tm} {t}{loc}")

    uni_label = " · ".join(x for x in (prof.get("university"), prof.get("department"), prof.get("grade")) if x)
    return {
        "ok": True,
        "date": cur_date.isoformat(),
        "day_name": DAY_IDX_TO_TR[day_idx],
        "university_label": uni_label,
        "needs_university_onboarding": not bool(prof.get("university")),
        "today_courses": today_courses,
        "course_lines": course_lines,
        "exam_lines": exam_lines,
        "event_lines": event_lines,
        "google_connected": is_google_calendar_connected(),
    }


def format_academic_context_for_prompt() -> str:
    """Sistem promptuna eklenecek üniversite, ders programı ve sınav haftası bağlamını üretir."""
    st = load_schedule()
    prof = st["profile"]
    lines: list[str] = []
    uni = " · ".join(x for x in (prof.get("university"), prof.get("department"), prof.get("grade")) if x)
    if uni:
        lines.append(f"Kullanıcının Okulu/Bölümü: {uni}")
    else:
        lines.append(
            "Kullanıcının okuduğu üniversite/bölüm henüz kayıtlı değil. "
            "Ders, sınav veya programdan bahsettiğinde nazikçe hangi üniversitede/bölümde okuduğunu sor ve set_university_profile aracıyla kaydet."
        )
    if st["courses"]:
        c_str = "; ".join(
            f"{c['day']} {c['start_time']}-{c['end_time']} {c['name']}" + (f" [Sınıf: {c['room']}]" if c.get("room") else "")
            for c in st["courses"][:18]
        )
        lines.append(f"Haftalık Ders Programı: {c_str}")
    if st["exam_weeks"]:
        e_str = "; ".join(f"{e['name']} ({e['start_date']}..{e['end_date']})" for e in st["exam_weeks"][:8])
        lines.append(f"Sınav Haftaları: {e_str}")
    return "\n".join(lines)
