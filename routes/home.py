import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from flask import Blueprint, current_app, render_template, redirect, request, session, url_for, jsonify
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from models import db, users, profiles, data
from constants import USERID, PROFILEID
from login import validTokenChecker
from utils.session_helpers import (
    get_active_profile, get_username, get_active_profile_name,
    get_profile_list,
)
from utils.formatting import local_today
from utils.profile_images import get_profile_image_url
from utils.home_service import (
    build_home_context, build_home_json_state, get_previous_effective_maxhours,
)

home_bp = Blueprint('home', __name__)

# Die Auswertung läuft Monat für Monat ab dem ersten Eintrag; extreme Jahre würden sie lahmlegen.
MIN_YEAR = 2000
MAX_YEAR = 2100
MAX_HOURS_PER_DAY = Decimal('24')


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


def _parse_day_time(value):
    hours = _parse_clock(value)
    if hours > MAX_HOURS_PER_DAY:
        raise ValueError("Tagesarbeitszeit muss zwischen 00:00 und 24:00 liegen")
    return hours


def _get_day_entry(profile_id, day):
    return db.session.query(data).filter(data.profileid == profile_id, data.date == day).first()


def _update_day_hours(profile_id, day, calculate):
    """Setzt die Stunden eines Tages und liefert die tatsächliche Änderung zurück."""
    entry = _get_day_entry(profile_id, day)
    current = entry.data if entry and entry.data is not None else Decimal('0')
    # Ältere Einträge über 24 h bleiben erhalten, wachsen aber nicht weiter.
    new_hours = min(max(calculate(current), Decimal('0')), max(current, MAX_HOURS_PER_DAY))

    if new_hours > 0:
        if entry is None:
            entry = data(userid=session.get(USERID), profileid=profile_id, date=day)
            db.session.add(entry)
        entry.data = new_hours
    elif entry is not None:
        entry.data = None
        entry.categoryid = None
        if entry.maxhours is None:
            db.session.delete(entry)
    return new_hours - current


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
    user_id = active_profile.id if active_profile else None
    wants_json = request.headers.get("X-Requested-With") == "fetch" or request.accept_mimetypes.best == "application/json"

    if request.method == "POST":
        action = request.form.get('action')
        day_delta = Decimal('0')

        try:
            # Ein ungültiges Datum darf nicht stillschweigend auf "heute" gebucht werden.
            selected_date = _parse_date(request.form.get('selected_date') or request.args.get('date'))
            if selected_date is None:
                raise ValueError("Ungültiges Datum")
            if active_profile is None:
                raise ValueError("Kein Arbeitsprofil vorhanden")

            # Profilzeile sperren, damit schnelle Mehrfachklicks nacheinander statt gleichzeitig rechnen.
            db.session.query(profiles.id).filter(profiles.id == user_id).with_for_update().one()

            if action == 'set_max_hours':
                _set_max_hours(user_id, selected_date, request.form.get('max_hours', ''))
            elif action in ('add_30', 'sub_30'):
                step = Decimal('0.5') if action == 'add_30' else Decimal('-0.5')
                day_delta = _update_day_hours(user_id, selected_date, lambda current: current + step)
            elif action == 'set_time':
                new_hours = _parse_day_time(request.form.get('time_value') or '')
                day_delta = _update_day_hours(user_id, selected_date, lambda current: new_hours)
            else:
                raise ValueError("Unbekannte Aktion")

            db.session.commit()

        except (ValueError, InvalidOperation, SQLAlchemyError) as e:
            db.session.rollback()
            current_app.logger.warning("Home-Aktion fehlgeschlagen: %s", e)
            if wants_json:
                return jsonify({"error": "action could not be saved"}), 400
            return redirect(url_for('home.home'))

        if wants_json:
            home_context = build_home_context(user_id, selected_date, include_total_hours=True, include_overview=False)
            response_state = build_home_json_state(home_context)
            response_state['data_changed'] = True
            if action != 'set_max_hours':
                response_state['day_total_hours_delta'] = float(day_delta)
            return jsonify(response_state)

        return redirect(f"/home?date={selected_date.isoformat()}")

    selected_date = _parse_date(request.args.get('date')) or local_today()
    include_overview = request.args.get('include_overview') == '1'
    home_context = build_home_context(
        user_id,
        selected_date,
        include_total_hours=not wants_json,
        include_overview=include_overview if wants_json else False
    )

    if wants_json:
        return jsonify(build_home_json_state(home_context))

    return render_template(
        'home.html',
        user_id=user_id,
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
        edit_time=home_context['edit_time'],
        edit_time_24h=home_context['edit_time_24h'],
        profiles=get_profile_list(), active_profile_id=user_id,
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
