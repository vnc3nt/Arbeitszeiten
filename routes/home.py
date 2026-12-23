import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Blueprint, current_app, render_template, redirect, request, session, url_for, jsonify
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from models import db, users, profiles, data, tasks
from constants import USERID, PROFILEID
from login import validTokenChecker
from utils.session_helpers import (
    get_active_profile, get_current_language, get_username, get_active_profile_name,
    get_profile_list,
)
from translations import get_translation
from utils.formatting import local_today
from utils.profile_images import get_profile_image_url
from utils.task_service import (
    DAY_MINUTES, TaskError, add_task, clean_title, ensure_untimed, get_open_task, is_stale,
    lock_user, pause_task, resume_task, set_duration, set_times, start_task, store_day_total,
    sync_open_task,
)
from utils.home_service import (
    build_home_context, build_home_json_state, get_previous_effective_maxhours,
)

home_bp = Blueprint('home', __name__)

# Die Auswertung läuft Monat für Monat ab dem ersten Eintrag; extreme Jahre würden sie lahmlegen.
MIN_YEAR = 2000
MAX_YEAR = 2100


def _parse_date(value):
    try:
        parsed = datetime.strptime(value or '', '%Y-%m-%d').date()
    except ValueError:
        return None
    return parsed if MIN_YEAR <= parsed.year <= MAX_YEAR else None


def _parse_clock(value):
    """Wandelt 'H:MM' in Dezimalstunden um."""
    match = re.fullmatch(r'([0-9]{1,3}):([0-5][0-9])', value.strip())
    if not match:
        raise ValueError("Ungültige Zeitangabe")
    return Decimal(match[1]) + Decimal(match[2]) / Decimal(60)


def _parse_minutes(value, midnight_is_end=False):
    """Wandelt 'HH:MM' in Minuten um; leer bedeutet "nicht angegeben"."""
    if not value:
        return None
    match = re.fullmatch(r'([01][0-9]|2[0-3]):([0-5][0-9])', value.strip())
    if not match:
        raise ValueError("Ungültige Uhrzeit")
    minutes = int(match[1]) * 60 + int(match[2])
    return DAY_MINUTES if midnight_is_end and minutes == 0 else minutes


def _get_day_entry(profile_id, day):
    return db.session.query(data).filter(data.profileid == profile_id, data.date == day).first()


def _get_task(user_id, profile_id, day):
    task_id = request.form.get('task_id', type=int)
    if task_id is None:
        raise ValueError("Keine Aufgabe angegeben")
    query = db.session.query(tasks).filter_by(userid=user_id, profileid=profile_id)
    if task_id == 0:
        # Alter Eintrag ohne gespeicherten Block
        ensure_untimed(user_id, profile_id, day)
        task = query.filter_by(date=day, start_min=None).first()
    else:
        task = query.filter_by(id=task_id).first()
    if task is None:
        raise TaskError("task.error.not_found")
    return task


def _run_task_action(action, user_id, profile_id, day):
    """Führt eine Buchung aus und liefert (ID der betroffenen Aufgabe, anzuzeigender Tag)."""
    form = request.form
    if action == 'start':
        return start_task(user_id, profile_id).id, local_today()
    if action == 'pause':
        task = pause_task(user_id)
    elif action == 'resume':
        task = resume_task(user_id, profile_id)
    elif action == 'add_task':
        start = _parse_minutes(form.get('start'))
        end = _parse_minutes(form.get('end'), midnight_is_end=True)
        if start is None or end is None:
            raise TaskError("task.error.range")
        task = add_task(
            user_id, profile_id, day, start, end, form.get('title'), form.get('duration', type=int)
        )
    elif action == 'finish_stale':
        # Die vergessene Aufgabe kann in einem anderen Profil liegen.
        task = get_open_task(user_id)
        end = _parse_minutes(form.get('end'), midnight_is_end=True)
        if task is None or task.id != form.get('task_id', type=int) or not is_stale(task):
            raise TaskError("task.error.not_found")
        if end is None:
            raise TaskError("task.error.range")
        set_times(task, end=end)
    else:
        task = _get_task(user_id, profile_id, day)
        if action == 'set_title':
            task.title = clean_title(form.get('title'))
        elif action == 'delete_task':
            task_day = task.date
            db.session.delete(task)
            store_day_total(user_id, profile_id, task_day)
            return None, day
        elif is_stale(task):
            raise TaskError("task.error.stale")
        elif action in ('add_30', 'sub_30'):
            set_duration(task, delta=30 if action == 'add_30' else -30)
        elif action == 'set_duration':
            minutes = _parse_minutes(form.get('duration'))
            if minutes is None:
                raise ValueError("Keine Dauer angegeben")
            set_duration(task, minutes=minutes)
        elif action == 'set_times':
            set_times(
                task,
                start=_parse_minutes(form.get('start')),
                end=_parse_minutes(form.get('end'), midnight_is_end=True),
            )
        else:
            raise ValueError("Unbekannte Aktion")
    store_day_total(task.userid, task.profileid, task.date)
    return task.id, day


def _set_max_hours(profile_id, day, raw_value):
    raw_value = raw_value.strip().replace(',', '.')
    if not raw_value:
        max_hours = None
    elif ':' in raw_value:
        max_hours = _parse_clock(raw_value)
    else:
        max_hours = Decimal(raw_value)
    if max_hours is not None and not (Decimal('0.01') <= max_hours <= Decimal('999.99')):
        raise ValueError("Monatsstunden müssen zwischen 0,01 und 999,99 liegen")

    # Entspricht der Wert dem Vormonat, genügt die Vererbung.
    if max_hours is not None and max_hours == get_previous_effective_maxhours(profile_id, day):
        max_hours = None

    first_of_month = day.replace(day=1)
    entry = _get_day_entry(profile_id, first_of_month)
    if max_hours is not None:
        if entry is None:
            entry = data(userid=session.get(USERID), profileid=profile_id, date=first_of_month)
            db.session.add(entry)
        entry.maxhours = max_hours
    elif entry is not None:
        entry.maxhours = None
        if entry.data is None and entry.categoryid is None:
            db.session.delete(entry)


@home_bp.route('/home', methods=["GET", "POST"])
@validTokenChecker
def home():
    active_profile = get_active_profile()
    profile_id = active_profile.id if active_profile else None
    user_id = session.get(USERID)
    wants_json = request.headers.get("X-Requested-With") == "fetch" or request.accept_mimetypes.best == "application/json"

    if request.method == "POST":
        action = request.form.get('action')
        task_id = None

        try:
            # Ein ungültiges Datum darf nicht stillschweigend auf "heute" gebucht werden.
            selected_date = _parse_date(request.form.get('selected_date') or request.args.get('date'))
            if selected_date is None:
                raise ValueError("Ungültiges Datum")
            if active_profile is None:
                raise ValueError("Kein Arbeitsprofil vorhanden")

            # Pausierte Aufgabe von gestern abschließen, bevor neu gebucht wird
            sync_open_task(user_id)
            # Schnelle Mehrfachklicks und mehrere Geräte rechnen nacheinander statt gleichzeitig.
            lock_user(user_id)

            if action == 'set_max_hours':
                _set_max_hours(profile_id, selected_date, request.form.get('max_hours', ''))
            else:
                task_id, selected_date = _run_task_action(action, user_id, profile_id, selected_date)

            db.session.commit()

        except (ValueError, InvalidOperation, SQLAlchemyError) as e:
            db.session.rollback()
            current_app.logger.warning("Home-Aktion fehlgeschlagen: %s", e)
            if wants_json:
                key = e.key if isinstance(e, TaskError) else 'task.error.generic'
                return jsonify({"error": get_translation(key, get_current_language())}), 400
            return redirect(url_for('home.home'))

        if wants_json:
            response_state = build_home_json_state(
                build_home_context(user_id, profile_id, selected_date, include_overview=False)
            )
            response_state['data_changed'] = True
            response_state['task_id'] = task_id
            return jsonify(response_state)

        return redirect(f"/home?date={selected_date.isoformat()}")

    sync_open_task(user_id)
    selected_date = _parse_date(request.args.get('date')) or local_today()
    home_context = build_home_context(
        user_id, profile_id, selected_date,
        include_overview=wants_json and request.args.get('include_overview') == '1',
    )

    if wants_json:
        return jsonify(build_home_json_state(home_context))

    return render_template(
        'home.html',
        user_id=profile_id,
        home_state=build_home_json_state(home_context),
        get_username=get_username,
        get_active_profile_name=get_active_profile_name,
        profile_image_url=get_profile_image_url(),
        selected_date=home_context['selected_date'],
        selected_date_display=home_context['selected_date_display'],
        selected_month_name=home_context['selected_month_name'],
        current_max_hours=home_context['current_max_hours_display'],
        current_max_hours_numeric=home_context['current_max_hours_numeric'],
        suggested_max_hours=home_context['suggested_max_hours_display'],
        total_hours=home_context['total_hours'],
        total_hours_numeric=home_context['total_hours_numeric'],
        month_hours=home_context['month_hours'],
        month_hours_numeric=home_context['month_hours_numeric'],
        overview_data=home_context['overview_data'],
        profiles=get_profile_list(), active_profile_id=profile_id,
        active_profile=active_profile
    )


@home_bp.route('/profiles/switch', methods=['POST'])
@validTokenChecker
def switch_profile():
    profile_id = request.form.get('profile_id', type=int)
    profile = db.session.query(profiles).filter_by(
        id=profile_id, userid=session.get(USERID), visible=True
    ).first()
    if profile is None:
        return jsonify(error="Profil nicht gefunden"), 404
    session[PROFILEID] = profile.id
    user = db.session.query(users).filter_by(id=session.get(USERID)).first()
    if user:
        user.last_profile_id = profile.id
        db.session.commit()
    return redirect(url_for('home.home'))


@home_bp.route('/profiles/create', methods=['POST'])
@validTokenChecker
def create_profile():
    name = (request.form.get('name') or '').strip()
    maxhours_value = (request.form.get('maxhours') or '').strip().replace(',', '.')
    color_val = (request.form.get('color') or '').strip()
    if not name or len(name) > 30:
        return jsonify(error="Der Profilname muss zwischen 1 und 30 Zeichen lang sein"), 400
    try:
        maxhours = Decimal(maxhours_value)
    except InvalidOperation:
        return jsonify(error="Bitte gültige Monatsstunden angeben"), 400
    if not maxhours.is_finite() or maxhours < Decimal("0.01") or maxhours > Decimal("999.99"):
        return jsonify(error="Die Monatsstunden müssen zwischen 0,01 und 999,99 liegen"), 400

    clean_color = None
    if color_val:
        if re.match(r'^#[0-9a-fA-F]{6}$', color_val):
            clean_color = color_val

    if db.session.query(profiles).filter_by(userid=session.get(USERID), name=name).first():
        return jsonify(error="Dieses Profil existiert bereits"), 409
    next_pos = (db.session.query(func.max(profiles.position)).filter_by(userid=session.get(USERID)).scalar() or 0) + 1
    profile = profiles(
        userid=session.get(USERID),
        name=name,
        maxhours=maxhours,
        visible=True,
        position=next_pos,
        color=clean_color,
    )
    db.session.add(profile)
    db.session.commit()
    session[PROFILEID] = profile.id
    user = db.session.query(users).filter_by(id=session.get(USERID)).first()
    if user:
        user.last_profile_id = profile.id
        db.session.commit()
    return redirect(url_for('home.home'))


@home_bp.route('/count', methods=['GET'])
@validTokenChecker
def count_entries():  # sourcery skip: use-named-expression
    from sqlalchemy import distinct
    user = db.session.query(users).filter(users.id == session.get(USERID)).first()
    if user:
        count = db.session.query(func.count(distinct(data.date))).filter(
            data.profileid == session.get(PROFILEID)
        ).scalar()
        return jsonify(count=count)
    else:
        return jsonify(error="User not found"), 404
