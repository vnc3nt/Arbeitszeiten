"""Aufgabenblöcke eines Tages.

Alle Zeiten sind Minuten seit Mitternacht in der App-Zeitzone. Die Dauer ist bewusst
unabhängig von Start und Ende: Pausen und manuelle Korrekturen verkürzen nur die Dauer.

- Block ohne Startzeit: Stunden ohne Uhrzeit (Einträge von vor den Aufgabenblöcken).
- Block ohne Endzeit: offene Aufgabe. Sie läuft (running_since) oder ist pausiert (paused_at).
  Pro Benutzer gibt es höchstens eine offene Aufgabe, auch über mehrere Profile hinweg.

Die Tabelle `data` enthält weiterhin die Tagessumme und bleibt die Grundlage für
Monat, Übersicht, Export und API. Jede Änderung an Blöcken schreibt sie neu.
"""
from decimal import Decimal

from sqlalchemy import func

from models import data, db, profiles, tasks, users
from utils import formatting

DAY_MINUTES = 24 * 60
MAX_TITLE_LENGTH = 200


class TaskError(ValueError):
    """Fachlicher Fehler; `key` ist der Übersetzungsschlüssel für die Meldung."""

    def __init__(self, key):
        super().__init__(key)
        self.key = key


def now_minute():
    now = formatting.local_now()
    return now.hour * 60 + now.minute


def lock_user(user_id):
    """Serialisiert alle Buchungen eines Benutzers (schnelle Klicks, mehrere Geräte)."""
    db.session.query(users.id).filter(users.id == user_id).with_for_update().one()


def clean_title(value):
    return "".join(c for c in " ".join((value or "").split()) if c.isprintable())[:MAX_TITLE_LENGTH]


# --- Berechnungen -----------------------------------------------------------

def is_open(task):
    return task.start_min is not None and task.end_min is None


def is_stale(task):
    """Läuft noch von einem früheren Tag; das echte Ende kennt nur der Benutzer."""
    return is_open(task) and task.date < formatting.local_today()


def _open_limit(task):
    """Bis hierhin reicht eine offene Aufgabe: jetzt oder der nächste Block."""
    if is_stale(task):
        return task.running_since if task.running_since is not None else task.paused_at
    next_start = db.session.query(func.min(tasks.start_min)).filter(
        tasks.profileid == task.profileid,
        tasks.date == task.date,
        tasks.id != task.id,
        tasks.start_min >= task.start_min,
    ).scalar()
    limit = now_minute()
    if next_start is not None:
        limit = min(limit, next_start)
    return max(limit, task.start_min)


def span_end(task):
    return _open_limit(task) if is_open(task) else task.end_min


def live_duration(task):
    if not is_open(task) or task.running_since is None:
        return task.worked_min
    limit = _open_limit(task)
    return min(task.worked_min + max(0, limit - task.running_since), limit - task.start_min)


def _deducted(task):
    """Abgezogene Minuten (Pausen, Korrekturen); bleiben beim Ändern der Zeiten abgezogen."""
    duration = live_duration(task)
    if is_open(task) and task.paused_at is not None:
        end = max(task.paused_at, task.start_min + duration)
    else:
        end = span_end(task)
    return max(0, end - task.start_min - duration)


# --- Datenzugriff -----------------------------------------------------------

def get_day_tasks(profile_id, day):
    return db.session.query(tasks).filter(
        tasks.profileid == profile_id, tasks.date == day
    ).order_by(tasks.start_min.asc().nulls_first(), tasks.id.asc()).all()


def get_open_task(user_id):
    return db.session.query(tasks).filter(
        tasks.userid == user_id, tasks.start_min.isnot(None), tasks.end_min.is_(None)
    ).first()


def _get_day_entry(profile_id, day):
    return db.session.query(data).filter(data.profileid == profile_id, data.date == day).first()


def _to_hours(minutes):
    return (Decimal(minutes) / Decimal(60)).quantize(Decimal("0.00001"))


def _to_minutes(hours):
    return int((Decimal(hours) * 60).to_integral_value(rounding="ROUND_HALF_UP"))


def store_day_total(user_id, profile_id, day):
    """Schreibt die Summe aller Blöcke als Tagesstunden."""
    db.session.flush()
    hours = _to_hours(sum(live_duration(task) for task in get_day_tasks(profile_id, day)))
    entry = _get_day_entry(profile_id, day)
    if hours > 0:
        if entry is None:
            entry = data(userid=user_id, profileid=profile_id, date=day)
            db.session.add(entry)
        if entry.data != hours:
            entry.data = hours
    elif entry is not None:
        entry.data = None
        entry.categoryid = None
        if entry.maxhours is None:
            db.session.delete(entry)
    db.session.flush()


def ensure_untimed(user_id, profile_id, day):
    """Macht aus einer bisherigen reinen Tagessumme einen Block ohne Uhrzeit."""
    if db.session.query(tasks.id).filter_by(profileid=profile_id, date=day).first():
        return
    entry = _get_day_entry(profile_id, day)
    if entry is not None and entry.data:
        db.session.add(tasks(
            userid=user_id, profileid=profile_id, date=day, title="",
            worked_min=_to_minutes(entry.data),
        ))
        db.session.flush()


def set_day_total(user_id, profile_id, day, hours):
    """Setzt die Tagessumme von außen (API). Blöcke mit Uhrzeit bleiben unangetastet."""
    day_tasks = get_day_tasks(profile_id, day)
    timed = sum(live_duration(task) for task in day_tasks if task.start_min is not None)
    rest = _to_minutes(str(hours or 0)) - timed
    if rest < 0:
        raise TaskError("task.error.below_blocks")
    untimed = next((task for task in day_tasks if task.start_min is None), None)
    if untimed is not None:
        untimed.worked_min = rest
    elif rest:
        db.session.add(tasks(userid=user_id, profileid=profile_id, date=day, title="", worked_min=rest))
    store_day_total(user_id, profile_id, day)


# --- Offene Aufgabe ---------------------------------------------------------

def _close(task):
    """Beendet eine offene Aufgabe jetzt bzw. zum Zeitpunkt der Pause."""
    duration = live_duration(task)
    end = task.paused_at if task.paused_at is not None else _open_limit(task)
    task.end_min = max(end, task.start_min + duration)
    task.worked_min = duration
    task.running_since = task.paused_at = None
    if task.end_min == task.start_min and not task.title:
        db.session.delete(task)
    store_day_total(task.userid, task.profileid, task.date)


def sync_open_task(user_id):
    """Bringt die Tagessumme der offenen Aufgabe auf den aktuellen Stand."""
    if get_open_task_id(user_id) is None:
        return
    lock_user(user_id)
    task = db.session.query(tasks).filter_by(id=get_open_task_id(user_id)).populate_existing().first()
    if task is not None:
        if is_stale(task) and task.paused_at is not None:
            _close(task)
        else:
            store_day_total(user_id, task.profileid, task.date)
    db.session.commit()


def get_open_task_id(user_id):
    return db.session.query(tasks.id).filter(
        tasks.userid == user_id, tasks.start_min.isnot(None), tasks.end_min.is_(None)
    ).scalar()


def _close_open_task(user_id):
    task = get_open_task(user_id)
    if task is None:
        return
    if is_stale(task) and task.running_since is not None:
        raise TaskError("task.error.stale")
    _close(task)


# --- Aktionen ---------------------------------------------------------------

def _check_free(profile_id, day, start, end, ignore_id=None):
    for other in get_day_tasks(profile_id, day):
        if other.id == ignore_id or other.start_min is None:
            continue
        if start < span_end(other) and end > other.start_min:
            raise TaskError("task.error.overlap")


def _check_range(day, start, end):
    if not 0 <= start < end <= DAY_MINUTES:
        raise TaskError("task.error.range")
    if day == formatting.local_today() and end > now_minute():
        raise TaskError("task.error.future")


def start_task(user_id, profile_id):
    _close_open_task(user_id)
    day, now = formatting.local_today(), now_minute()
    ensure_untimed(user_id, profile_id, day)
    if any(t.start_min is not None and t.end_min > now for t in get_day_tasks(profile_id, day)):
        raise TaskError("task.error.overlap")
    task = tasks(
        userid=user_id, profileid=profile_id, date=day, title="",
        start_min=now, worked_min=0, running_since=now,
    )
    db.session.add(task)
    db.session.flush()
    return task


def pause_task(user_id):
    task = get_open_task(user_id)
    if task is None or task.running_since is None:
        raise TaskError("task.error.not_running")
    if is_stale(task):
        raise TaskError("task.error.stale")
    task.worked_min, task.paused_at = live_duration(task), _open_limit(task)
    task.running_since = None
    return task


def resume_task(user_id, profile_id):
    """Setzt die pausierte Aufgabe fort oder öffnet die letzte des heutigen Tages wieder."""
    today, now = formatting.local_today(), now_minute()
    task = get_open_task(user_id)
    if task is None or task.profileid != profile_id or task.date != today:
        _close_open_task(user_id)
        timed = [t for t in get_day_tasks(profile_id, today) if t.start_min is not None]
        if not timed:
            raise TaskError("task.error.not_running")
        task = timed[-1]
        if task.end_min > now:
            raise TaskError("task.error.overlap")
        task.end_min = None
    elif task.running_since is not None:
        return task
    task.running_since, task.paused_at = now, None
    return task


def _set_duration(task, minutes):
    if task.start_min is None:
        others = sum(
            live_duration(t) for t in get_day_tasks(task.profileid, task.date) if t.id != task.id
        )
        # Ältere Einträge über 24 h bleiben erhalten, wachsen aber nicht weiter.
        limit = max(task.worked_min, DAY_MINUTES - others)
    else:
        limit = span_end(task) - task.start_min
    task.worked_min = min(max(minutes, 0), limit)
    if task.running_since is not None:
        task.running_since = _open_limit(task)


def set_duration(task, minutes=None, delta=None):
    _set_duration(task, live_duration(task) + delta if delta is not None else minutes)


def set_times(task, start=None, end=None):
    if task.start_min is None:
        raise TaskError("task.error.range")
    start = task.start_min if start is None else start
    deducted = _deducted(task)

    if is_open(task) and end is None:
        # Offene Aufgabe: nur der Start wandert, sie läuft weiter.
        limit = _open_limit(task)
        reference = limit if task.paused_at is None else max(task.paused_at, task.start_min + task.worked_min)
        if not 0 <= start <= limit:
            raise TaskError("task.error.range")
        _check_free(task.profileid, task.date, start, max(limit, start + 1), task.id)
        task.start_min = start
        task.worked_min = min(max(reference - start - deducted, 0), limit - start)
        if task.running_since is not None:
            task.running_since = limit
        else:
            task.paused_at = max(task.paused_at, start)
        return

    end = task.end_min if end is None else end
    _check_range(task.date, start, end)
    _check_free(task.profileid, task.date, start, end, task.id)
    task.start_min, task.end_min = start, end
    task.worked_min = min(max(end - start - deducted, 0), end - start)
    task.running_since = task.paused_at = None


def add_task(user_id, profile_id, day, start, end, title, duration=None):
    ensure_untimed(user_id, profile_id, day)
    _check_range(day, start, end)
    _check_free(profile_id, day, start, end)
    span = end - start
    task = tasks(
        userid=user_id, profileid=profile_id, date=day, title=clean_title(title),
        start_min=start, end_min=end,
        worked_min=span if duration is None else min(max(duration, 0), span),
    )
    others = sum(live_duration(t) for t in get_day_tasks(profile_id, day))
    if others + task.worked_min > DAY_MINUTES:
        raise TaskError("task.error.day_full")
    db.session.add(task)
    db.session.flush()
    return task


# --- Ausgabe ----------------------------------------------------------------

def serialize_task(task):
    return {
        "id": task.id,
        "title": task.title,
        "start": task.start_min,
        "end": task.end_min,
        "duration": live_duration(task),
        "running": task.running_since is not None,
        "paused": task.paused_at is not None,
        "paused_at": task.paused_at,
    }


def build_task_state(user_id, profile_id, day, day_hours):
    today = formatting.local_today()
    day_tasks = [serialize_task(task) for task in get_day_tasks(profile_id, day)]
    if not day_tasks and day_hours:
        # Alter Eintrag: erst beim Bearbeiten wird daraus ein gespeicherter Block (id 0).
        day_tasks = [{
            "id": 0, "title": "", "start": None, "end": None,
            "duration": _to_minutes(day_hours), "running": False, "paused": False, "paused_at": None,
        }]

    now = formatting.local_now()
    state = {
        "tasks": day_tasks,
        "today": today.isoformat(),
        "now_seconds": now.hour * 3600 + now.minute * 60 + now.second,
        "stale_task": None,
        "running_elsewhere": None,
    }
    open_task = get_open_task(user_id)
    if open_task is not None:
        if is_stale(open_task):
            state["stale_task"] = {
                "id": open_task.id, "title": open_task.title,
                "date": open_task.date.isoformat(), "start": open_task.start_min,
            }
        elif open_task.profileid != profile_id:
            state["running_elsewhere"] = db.session.query(profiles.name).filter_by(
                id=open_task.profileid
            ).scalar()
    return state


def tasks_by_day(profile_ids):
    """Alle Blöcke der Profile für den Export, gruppiert nach (Profil, Datum)."""
    grouped = {}
    rows = db.session.query(tasks).filter(tasks.profileid.in_(profile_ids)).order_by(
        tasks.date, tasks.start_min.asc().nulls_first(), tasks.id
    )
    for task in rows:
        grouped.setdefault((task.profileid, task.date), []).append({
            "title": task.title,
            "start": task.start_min,
            "end": task.end_min,
            "open": is_open(task),
            "hours": _to_hours(live_duration(task)),
        })
    return grouped
