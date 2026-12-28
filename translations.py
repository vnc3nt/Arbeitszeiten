# -*- coding: utf-8 -*-
"""Internationalization (i18n) translation dictionaries and helpers for Arbeitszeiten."""

SUPPORTED_LANGUAGES = {
    'de': 'Deutsch',
    'en': 'English'
}

DEFAULT_LANGUAGE = 'de'

MONTH_NAMES = {
    'de': {
        1: 'Januar', 2: 'Februar', 3: 'März', 4: 'April',
        5: 'Mai', 6: 'Juni', 7: 'Juli', 8: 'August',
        9: 'September', 10: 'Oktober', 11: 'November', 12: 'Dezember'
    },
    'en': {
        1: 'January', 2: 'February', 3: 'March', 4: 'April',
        5: 'May', 6: 'June', 7: 'July', 8: 'August',
        9: 'September', 10: 'October', 11: 'November', 12: 'December'
    }
}

TRANSLATIONS = {
    'de': {
        # Common
        'common.cancel': 'Abbrechen',
        'common.save': 'Speichern',
        'common.close': 'Schließen',
        'common.delete': 'Löschen',
        'common.edit': 'Ändern',
        'common.back': 'Zur Startseite',
        'common.back_home': 'Zur Startseite',
        'common.back_simple': 'Zurück',
        'common.today': 'Heute',
        'common.total': 'Insgesamt',
        'common.error': 'Fehler',
        'common.success': 'Erfolgreich',
        
        # Menu
        'menu.donate': 'Spenden',
        'menu.settings': 'Einstellungen',
        'menu.logout': 'Abmelden',
        'menu.impressum': 'Impressum',
        'menu.dpa': 'Datenschutzerklärung',
        'menu.agb': 'AGB',

        # Impressum
        
        # Home
        'task.start': 'Start',
        'task.end': 'Ende',
        'task.now': 'Jetzt',
        'task.duration': 'Dauer',
        'task.date': 'Tag',
        'task.title_label': 'Titel der Aufgabe',
        'task.title_placeholder': 'Was machst du?',
        'task.title_placeholder_past': 'Was hast du gemacht?',
        'task.untitled': 'Ohne Titel',
        'task.untimed': 'Ohne Uhrzeit',
        'task.day_blocks': 'Aufgaben des Tages',
        'task.running': 'läuft',
        'task.paused': 'pausiert',
        'task.to': 'bis',
        'task.begin': 'Starten',
        'task.pause': 'Pause',
        'task.resume': 'Weiter',
        'task.next': 'Nächste Aufgabe',
        'task.add': 'Nachtragen',
        'task.insert': 'Eintragen',
        'task.insert_here': 'Aufgabe einfügen',
        'task.less': '30 Minuten weniger',
        'task.more': '30 Minuten mehr',
        'task.empty_today': 'Heute noch nichts eingetragen',
        'task.empty_day': 'An diesem Tag ist nichts eingetragen',
        'task.running_elsewhere': 'Im Profil „{name}“ ist noch eine Aufgabe offen. Sie wird beendet, wenn du hier startest.',
        'task.delete': 'Aufgabe löschen',
        'task.delete_question': 'Aufgabe löschen?',
        'task.delete_text': 'Die Zeit wird vom Tag abgezogen.',
        'task.stale_title': 'Pause vergessen?',
        'task.stale_text': '„{title}“ läuft noch seit {date}, {time} Uhr. Wann hast du aufgehört?',
        'task.error.generic': 'Änderung konnte nicht gespeichert werden. Bitte erneut versuchen.',
        'task.error.overlap': 'Zu dieser Zeit gibt es schon eine Aufgabe.',
        'task.error.range': 'Das Ende muss nach dem Start liegen.',
        'task.error.future': 'Die Zeit liegt in der Zukunft.',
        'task.error.stale': 'Eine frühere Aufgabe ist noch offen. Bitte trage zuerst ihr Ende ein.',
        'task.error.not_running': 'Gerade läuft keine Aufgabe.',
        'task.error.not_found': 'Diese Aufgabe gibt es nicht mehr.',
        'task.error.day_full': 'Ein Tag kann höchstens 24 Stunden haben.',
        'task.error.below_blocks': 'Der Wert ist kleiner als die Zeit der eingetragenen Aufgaben.',
        'home.new_profile': '+ Neues Profil erstellen',
        'home.max_hours_title': 'Maximale Stunden pro Monat',
        'home.max_hours_hint': 'Bitte geben Sie die Stundenanzahl pro Monat ein (z.B. 35, 35.5 oder 35,5)',
        'home.overview_title': 'Arbeitszeiten-Übersicht',
        'home.overview_loading': 'Übersicht wird bei Bedarf geladen.',
        
        # Settings
        'settings.title': 'Kontoeinstellungen',
        'settings.subtitle': 'Verwalte dein Konto, dein Profilbild und deine Arbeitsprofile.',
        'settings.account.title': 'Konto',
        'settings.account.desc': 'Persönliche Kontodaten, Profilbild und Sicherheit',
        'settings.account.change_avatar': 'Profilbild ändern',
        'settings.account.change_username': 'Benutzernamen ändern',
        'settings.account.change_password': 'Passwort ändern',
        'settings.appearance.title': 'Darstellung',
        'settings.appearance.desc': 'Design- und Spracheinstellungen',
        'settings.appearance.change_language': 'Sprache ändern',
        'settings.appearance.theme': 'Design',
        'settings.appearance.theme_auto': 'Auto',
        'settings.appearance.theme_dark': 'Dunkel',
        'settings.appearance.theme_light': 'Hell',
        'settings.profiles.title': 'Arbeitsprofile',
        'settings.profiles.desc': 'Profile sortieren, umbenennen, ausblenden oder löschen',
        'settings.profiles.manage': 'Profile bearbeiten',
        'settings.export.title': 'Daten exportieren',
        'settings.export.desc': 'Arbeitszeiten als PDF-Dokument oder Excel-Tabelle herunterladen',
        'settings.export.btn': 'Daten exportieren',
        'settings.danger.title': 'Account',
        'settings.danger.desc': 'Diese Aktion kann nicht rückgängig gemacht werden.',
        'settings.danger.delete': 'Account löschen',
        
        # Dialogs
        'dialog.export.title': 'Arbeitszeiten exportieren',
        'dialog.export.desc': 'Wähle das Format und die gewünschten Arbeitsprofile aus',
        'dialog.export.format_label': 'Export-Format',
        'dialog.export.format_pdf': 'PDF',
        'dialog.export.format_excel': 'Excel',
        'dialog.export.profiles_label': 'Arbeitsprofile',
        'dialog.export.select_all': 'Alle auswählen',
        'dialog.export.deselect_all': 'Keine auswählen',
        'dialog.export.no_profiles': 'Keine Arbeitsprofile gefunden',
        'dialog.export.error_no_profile_selected': 'Bitte wähle mindestens ein Profil aus.',
        'dialog.export.submit': 'Jetzt exportieren',
        'dialog.username.title': 'Benutzernamen ändern',
        'dialog.username.desc': 'Wähle einen neuen Benutzernamen für deinen Account',
        'dialog.username.placeholder': 'Neuer Benutzername',
        'dialog.username.submit': 'Speichern',
        
        'dialog.password.title': 'Passwort ändern',
        'dialog.password.desc': 'Verwende mindestens 10 Zeichen für ein sicheres Passwort',
        'dialog.password.current': 'Aktuelles Passwort',
        'dialog.password.new': 'Neues Passwort',
        'dialog.password.confirm': 'Neues Passwort bestätigen',
        'dialog.password.submit': 'Passwort aktualisieren',
        
        'dialog.avatar.title': 'Profilbild ändern',
        'dialog.avatar.desc': 'Lade ein neues Profilbild hoch (PNG, JPG oder WEBP bis 2 MB)',
        'dialog.avatar.choose': 'Bild auswählen',
        'dialog.avatar.hint': 'Erlaubt sind PNG, JPG und WEBP bis 2 MB. Das Bild wird quadratisch zugeschnitten.',
        'dialog.avatar.zoom': 'Zoom',
        'dialog.avatar.move_hint': 'Bild im Ausschnitt verschieben',
        'dialog.avatar.reset': 'Standardbild wiederherstellen',
        'dialog.avatar.submit': 'Speichern',
        
        'dialog.language.title': 'Sprache ändern',
        'dialog.language.desc': 'Wähle deine bevorzugte Sprache für die Benutzeroberfläche',
        'dialog.language.de': 'Deutsch',
        'dialog.language.en': 'English',
        'dialog.language.submit': 'Übernehmen',
        
        'dialog.profiles.title': 'Arbeitsprofile bearbeiten',
        'dialog.profiles.desc': 'Reihenfolge per Ziehen ändern, Namen direkt im Feld bearbeiten',
        'dialog.profiles.placeholder': 'Profilname',
        'dialog.profiles.color_hint': 'Profilfarbe ändern',
        'dialog.profiles.new_title': 'Neues Arbeitsprofil',
        'dialog.profiles.name': 'Name des Profils',
        'dialog.profiles.maxhours': 'Monatsstunden',
        'dialog.profiles.color': 'Farbe',
        'dialog.profiles.drag_hint': 'Reihenfolge durch Ziehen ändern',
        'dialog.profiles.show': 'Profil einblenden',
        'dialog.profiles.hide': 'Profil ausblenden',
        'dialog.profiles.delete': 'Profil löschen',
        'dialog.profiles.delete_confirm': 'Arbeitsprofil wirklich löschen?',
        
        'dialog.delete_acc.title': 'Account löschen',
        'dialog.delete_acc.desc': 'Gib dein Passwort zur Bestätigung ein. Alle Daten werden unwiderruflich gelöscht.',
        'dialog.delete_acc.password': 'Passwort eingeben',
        'dialog.delete_acc.submit': 'Account unwiderruflich löschen',
        
        # Auth
        'auth.login': 'Einloggen',
        'auth.register': 'Registrieren',
        'auth.login_subtitle': 'Willkommen zurück! Bitte melde dich an.',
        'auth.register_subtitle': 'Erstelle dein Konto, um deine Arbeitszeiten zu verwalten.',
        'auth.no_account': 'Noch kein Konto?',
        'auth.already_registered': 'Bereits registriert?',
        'auth.username': 'Benutzername',
        'auth.password': 'Passwort',
        'auth.password_repeat': 'Passwort wiederholen',
        'auth.username_available': 'Benutzername ist verfügbar',
        'auth.username_taken': 'Benutzername ist bereits vergeben',
        'auth.username_invalid': '3–30 Zeichen, nur Buchstaben, Zahlen sowie _ . - erlaubt',
        'auth.password_min_length': 'Passwort muss mindestens 10 Zeichen lang sein',
        'auth.password_mismatch': 'Passwörter müssen identisch sein',
        'auth.error.invalid_credentials': 'Benutzername oder Passwort ist falsch',
        'auth.error.terms_required': 'Bitte stimme den AGB zu.',
        'auth.error.username_exists': 'Benutzername existiert bereits.',
        'auth.error.password_common': 'Dieses Passwort ist zu einfach. Bitte wähle ein anderes.',
        'auth.terms_prefix': 'Ich stimme den',
        'auth.terms_suffix': ' zu.',
        'auth.privacy_prefix': 'Wie wir deine Daten verarbeiten, steht in der',
    },
    'en': {
        # Common
        'common.cancel': 'Cancel',
        'common.save': 'Save',
        'common.close': 'Close',
        'common.delete': 'Delete',
        'common.edit': 'Change',
        'common.back': 'Back to Home',
        'common.back_home': 'Back to Home',
        'common.back_simple': 'Back',
        'common.today': 'Today',
        'common.total': 'Total',
        'common.error': 'Error',
        'common.success': 'Success',
        
        # Menu
        'menu.donate': 'Donate',
        'menu.settings': 'Settings',
        'menu.logout': 'Log Out',
        'menu.impressum': 'Legal Notice',
        'menu.dpa': 'Privacy Policy',
        'menu.agb': 'Terms of Service',

        # Impressum
        
        # Home
        'task.start': 'Start',
        'task.end': 'End',
        'task.now': 'Now',
        'task.duration': 'Duration',
        'task.date': 'Day',
        'task.title_label': 'Task title',
        'task.title_placeholder': 'What are you doing?',
        'task.title_placeholder_past': 'What did you do?',
        'task.untitled': 'Untitled',
        'task.untimed': 'No time of day',
        'task.day_blocks': 'Tasks of the day',
        'task.running': 'running',
        'task.paused': 'paused',
        'task.to': 'to',
        'task.begin': 'Start',
        'task.pause': 'Pause',
        'task.resume': 'Resume',
        'task.next': 'Next task',
        'task.add': 'Add entry',
        'task.insert': 'Add',
        'task.insert_here': 'Insert task',
        'task.less': '30 minutes less',
        'task.more': '30 minutes more',
        'task.empty_today': 'Nothing logged today yet',
        'task.empty_day': 'Nothing logged on this day',
        'task.running_elsewhere': 'A task is still open in profile “{name}”. It ends when you start here.',
        'task.delete': 'Delete task',
        'task.delete_question': 'Delete task?',
        'task.delete_text': 'Its time is subtracted from the day.',
        'task.stale_title': 'Forgot to pause?',
        'task.stale_text': '“{title}” has been running since {date}, {time}. When did you stop?',
        'task.error.generic': 'The change could not be saved. Please try again.',
        'task.error.overlap': 'There is already a task at this time.',
        'task.error.range': 'The end must be after the start.',
        'task.error.future': 'This time is in the future.',
        'task.error.stale': 'An earlier task is still open. Please enter its end first.',
        'task.error.not_running': 'No task is running right now.',
        'task.error.not_found': 'This task no longer exists.',
        'task.error.day_full': 'A day can have at most 24 hours.',
        'task.error.below_blocks': 'The value is smaller than the time of the logged tasks.',
        'home.new_profile': '+ Create new profile',
        'home.max_hours_title': 'Maximum Hours per Month',
        'home.max_hours_hint': 'Please enter the monthly target hours (e.g. 35 or 35.5)',
        'home.overview_title': 'Work Hours Overview',
        'home.overview_loading': 'Overview will load on demand.',
        
        # Settings
        'settings.title': 'Account Settings',
        'settings.subtitle': 'Manage your account, profile picture and work profiles.',
        'settings.account.title': 'Account',
        'settings.account.desc': 'Personal account details, profile picture and security',
        'settings.account.change_avatar': 'Change Profile Picture',
        'settings.account.change_username': 'Change Username',
        'settings.account.change_password': 'Change Password',
        'settings.appearance.title': 'Appearance',
        'settings.appearance.desc': 'Theme and language settings',
        'settings.appearance.change_language': 'Change Language',
        'settings.appearance.theme': 'Theme',
        'settings.appearance.theme_auto': 'Auto',
        'settings.appearance.theme_dark': 'Dark',
        'settings.appearance.theme_light': 'Light',
        'settings.profiles.title': 'Work Profiles',
        'settings.profiles.desc': 'Reorder, rename, hide or delete profiles',
        'settings.profiles.manage': 'Manage Profiles',
        'settings.export.title': 'Export Data',
        'settings.export.desc': 'Download your work hours as a PDF document or Excel spreadsheet',
        'settings.export.btn': 'Export Data',
        'settings.danger.title': 'Danger Zone',
        'settings.danger.desc': 'This action cannot be undone.',
        'settings.danger.delete': 'Delete Account',
        
        # Dialogs
        'dialog.export.title': 'Export Work Hours',
        'dialog.export.desc': 'Choose the format and select the work profiles to include',
        'dialog.export.format_label': 'Export Format',
        'dialog.export.format_pdf': 'PDF Document (.pdf)',
        'dialog.export.format_excel': 'Excel Spreadsheet (.xlsx)',
        'dialog.export.profiles_label': 'Work Profiles',
        'dialog.export.select_all': 'Select all',
        'dialog.export.deselect_all': 'Deselect all',
        'dialog.export.no_profiles': 'No work profiles found',
        'dialog.export.error_no_profile_selected': 'Please select at least one work profile.',
        'dialog.export.submit': 'Export Now',
        'dialog.username.title': 'Change Username',
        'dialog.username.desc': 'Choose a new username for your account',
        'dialog.username.placeholder': 'New username',
        'dialog.username.submit': 'Save',
        
        'dialog.password.title': 'Change Password',
        'dialog.password.desc': 'Use at least 10 characters for a secure password',
        'dialog.password.current': 'Current password',
        'dialog.password.new': 'New password',
        'dialog.password.confirm': 'Confirm new password',
        'dialog.password.submit': 'Update Password',
        
        'dialog.avatar.title': 'Change Profile Picture',
        'dialog.avatar.desc': 'Upload a new profile picture (PNG, JPG or WEBP up to 2 MB)',
        'dialog.avatar.choose': 'Choose Image',
        'dialog.avatar.hint': 'PNG, JPG and WEBP up to 2 MB allowed. Image will be cropped square.',
        'dialog.avatar.zoom': 'Zoom',
        'dialog.avatar.move_hint': 'Drag image to adjust position',
        'dialog.avatar.reset': 'Restore Default Picture',
        'dialog.avatar.submit': 'Save',
        
        'dialog.language.title': 'Change Language',
        'dialog.language.desc': 'Choose your preferred language for the interface',
        'dialog.language.de': 'German (Deutsch)',
        'dialog.language.en': 'English',
        'dialog.language.submit': 'Apply',
        
        'dialog.profiles.title': 'Manage Work Profiles',
        'dialog.profiles.desc': 'Drag to reorder, edit names directly in the field',
        'dialog.profiles.placeholder': 'Profile name',
        'dialog.profiles.color_hint': 'Change profile color',
        'dialog.profiles.new_title': 'New Work Profile',
        'dialog.profiles.name': 'Profile Name',
        'dialog.profiles.maxhours': 'Monthly Hours',
        'dialog.profiles.color': 'Color',
        'dialog.profiles.drag_hint': 'Drag to reorder',
        'dialog.profiles.show': 'Show profile',
        'dialog.profiles.hide': 'Hide profile',
        'dialog.profiles.delete': 'Delete profile',
        'dialog.profiles.delete_confirm': 'Are you sure you want to delete this profile?',
        
        'dialog.delete_acc.title': 'Delete Account',
        'dialog.delete_acc.desc': 'Enter your password to confirm. All your data will be permanently deleted.',
        'dialog.delete_acc.password': 'Enter password',
        'dialog.delete_acc.submit': 'Permanently Delete Account',
        
        # Auth
        'auth.login': 'Log In',
        'auth.register': 'Register',
        'auth.login_subtitle': 'Welcome back! Please log in.',
        'auth.register_subtitle': 'Create your account to manage your work hours.',
        'auth.no_account': 'No account yet?',
        'auth.already_registered': 'Already registered?',
        'auth.username': 'Username',
        'auth.password': 'Password',
        'auth.password_repeat': 'Repeat password',
        'auth.username_available': 'Username is available',
        'auth.username_taken': 'Username is already taken',
        'auth.username_invalid': '3–30 characters; only letters, numbers, and _ . - are allowed',
        'auth.password_min_length': 'Password must be at least 10 characters long',
        'auth.password_mismatch': 'Passwords must match',
        'auth.error.invalid_credentials': 'The username or password is incorrect',
        'auth.error.terms_required': 'Please agree to the Terms of Service.',
        'auth.error.username_exists': 'Username already exists.',
        'auth.error.password_common': 'This password is too common. Please choose another one.',
        'auth.terms_prefix': 'I agree to the',
        'auth.terms_suffix': '.',
        'auth.privacy_prefix': 'How we process your data is explained in the',
    }
}


def get_translation(key: str, lang: str = 'de', **kwargs) -> str:
    """Retrieve translated string with fallback to German and then key."""
    lang_translations = TRANSLATIONS.get(lang, TRANSLATIONS['de'])
    text = lang_translations.get(key)
    if text is None:
        text = TRANSLATIONS['de'].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text


def get_month_name(month: int, lang: str = 'de') -> str:
    """Retrieve localized month name."""
    months = MONTH_NAMES.get(lang, MONTH_NAMES['de'])
    return months.get(month, '')


def get_translations_with_prefix(prefix: str, lang: str = 'de') -> dict:
    """Alle Texte eines Bereichs, z. B. zur Übergabe an JavaScript."""
    return {key: get_translation(key, lang) for key in TRANSLATIONS['de'] if key.startswith(prefix)}
