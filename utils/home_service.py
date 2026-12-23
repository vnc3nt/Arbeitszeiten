from decimal import Decimal
from sqlalchemy import func
from models import db, data, profiles
from translations import get_translation, get_month_name
from utils.formatting import (
    format_decimal_hours, format_total_hours_with_sign, get_month_start, get_next_month_start, local_today,
    serialize_overview_data,
)
from utils.session_helpers import get_current_language
from utils.task_service import build_task_state


def get_previous_effective_maxhours(user_id, target_date):
    first_of_month = get_month_start(target_date)
    return db.session.query(data.maxhours).filter(
        data.profileid == user_id,
        data.date < first_of_month,
        data.maxhours.isnot(None)
    ).order_by(data.date.desc()).limit(1).scalar()


def _load_month_hours(profile_id):
    """Summe aller Monate in einer Abfrage statt einer Abfrage je Monat."""
    month = func.date_trunc('month', data.date)
    rows = db.session.query(month, func.sum(data.data)).filter(
        data.profileid == profile_id, data.data.isnot(None)
    ).group_by(month)
    return {start.date().isoformat(): total for start, total in rows}


def build_home_context(account_id, user_id, selected_date, include_overview=True):
    """account_id ist der Benutzer, user_id (historisch so benannt) das Arbeitsprofil."""
    current_lang = get_current_language()

    month_hours_cache = _load_month_hours(user_id)
    max_hours_rows = db.session.query(data.date, data.maxhours).filter(
        data.profileid == user_id, data.maxhours.isnot(None)
    ).order_by(data.date).all()
    default_max_hours = db.session.query(profiles.maxhours).filter_by(id=user_id).scalar() or None

    def cached_month_maxhours(target_month):
        month_start = get_month_start(target_month)
        earlier = [row.maxhours for row in max_hours_rows if row.date <= month_start]
        return earlier[-1] if earlier else default_max_hours

    def cached_month_hours(target_month):
        return month_hours_cache.get(get_month_start(target_month).isoformat(), Decimal('0'))

    selected_date_str = selected_date.isoformat()
    today_label = get_translation('common.today', current_lang)
    selected_date_display = today_label if selected_date == local_today() else selected_date.strftime('%d.%m.%Y')

    day_total_hours = db.session.query(func.sum(data.data)).filter(
        data.profileid == user_id,
        data.date == selected_date
    ).scalar() or Decimal('0')

    month_hours_decimal = cached_month_hours(selected_date)

    current_max_hours = cached_month_maxhours(selected_date)
    current_max_hours_display = format_decimal_hours(current_max_hours) if current_max_hours is not None else None
    suggested_max_hours_display = current_max_hours_display or ""

    def calculate_total_deficit():
        earliest_entry = db.session.query(func.min(data.date)).filter(
            data.profileid == user_id,
            (data.data.isnot(None) | data.maxhours.isnot(None))
        ).scalar()

        if earliest_entry is None:
            return Decimal('0')

        total_deficit = Decimal('0')
        current_month = earliest_entry.replace(day=1)
        end_month = local_today().replace(day=1)

        while current_month <= end_month:
            current_maxhours = cached_month_maxhours(current_month)

            if current_maxhours is not None:
                month_actual_hours = cached_month_hours(current_month)
                total_deficit += month_actual_hours - current_maxhours

            current_month = get_next_month_start(current_month)

        return total_deficit

    def create_overview_data():
        if not include_overview:
            return None

        earliest_entry = db.session.query(func.min(data.date)).filter(
            data.profileid == user_id,
            (data.data.isnot(None) | data.maxhours.isnot(None))
        ).scalar()

        if earliest_entry is None:
            return {}

        all_entries = db.session.query(data).filter(
            data.profileid == user_id,
            (data.data.isnot(None) | data.maxhours.isnot(None))
        ).order_by(data.date.desc()).all()

        overview_data = {}
        current_month = earliest_entry.replace(day=1)
        end_month = local_today().replace(day=1)

        while current_month <= end_month:
            year = current_month.year
            month = current_month.month

            if year not in overview_data:
                overview_data[year] = {}

            if month not in overview_data[year]:
                overview_data[year][month] = {}

            month_maxhours = cached_month_maxhours(current_month)
            month_total = cached_month_hours(current_month)

            month_difference = None
            if month_maxhours is not None:
                month_difference = month_total - month_maxhours

            overview_data[year][month] = {
                'name': get_month_name(month, current_lang),
                'total_hours': month_total,
                'max_hours': month_maxhours,
                'difference': month_difference,
                'entries': []
            }

            current_month = get_next_month_start(current_month)

        for entry in all_entries:
            year = entry.date.year
            month = entry.date.month

            if entry.data is not None and entry.data > 0 and year in overview_data and month in overview_data[year]:
                overview_data[year][month]['entries'].append({
                    'date': entry.date,
                    'hours': entry.data
                })

        return overview_data

    total_deficit = calculate_total_deficit()
    overview_data = create_overview_data()

    return {
        'selected_date': selected_date_str,
        'selected_date_display': selected_date_display,
        'selected_month_name': get_month_name(selected_date.month, current_lang),
        'day_total_hours': day_total_hours,
        'task_state': build_task_state(account_id, user_id, selected_date, day_total_hours),
        'current_max_hours': current_max_hours,
        'current_max_hours_display': current_max_hours_display,
        'current_max_hours_numeric': float(current_max_hours) if current_max_hours is not None else 0,
        'suggested_max_hours_display': suggested_max_hours_display,
        'total_hours': format_total_hours_with_sign(total_deficit),
        'total_hours_numeric': float(total_deficit),
        'month_hours': format_decimal_hours(month_hours_decimal),
        'month_hours_numeric': float(month_hours_decimal),
        'overview_data': overview_data,
    }


def build_home_json_state(home_context):
    response = {
        'selected_date': home_context['selected_date'],
        'selected_date_display': home_context['selected_date_display'],
        'selected_month_name': home_context['selected_month_name'],
        'current_max_hours_display': home_context['current_max_hours_display'],
        'current_max_hours_numeric': home_context['current_max_hours_numeric'],
        'suggested_max_hours_display': home_context['suggested_max_hours_display'],
        'month_hours': home_context['month_hours'],
        'month_hours_numeric': home_context['month_hours_numeric'],
        'day_total_hours': float(home_context['day_total_hours']),
        'total_hours': home_context['total_hours'],
        'total_hours_numeric': home_context['total_hours_numeric'],
        **home_context['task_state'],
    }

    if home_context.get('overview_data') is not None:
        response['overview_data'] = serialize_overview_data(home_context['overview_data'])

    return response
