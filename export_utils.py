# -*- coding: utf-8 -*-
"""Export utilities for Arbeitszeiten: Excel (.xlsx) and PDF (.pdf) generation."""

import io
import re
import html
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Any, Tuple, Optional
from translations import get_month_name
from utils.design import design_token

# OpenPyXL
import openpyxl
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

# ReportLab
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfgen import canvas


def sanitize_excel_cell(value: str) -> str:
    if isinstance(value, str):
        # Steuerzeichen lassen openpyxl sonst mit IllegalCharacterError abbrechen
        value = ILLEGAL_CHARACTERS_RE.sub("", value)
        if value.startswith(("=", "+", "-", "@", "\t", "\r")):
            return f"'{value}"
    return value


# Farben kommen aus static/css/design.css
DEFAULT_ACCENT_HEX = design_token('primary').lstrip('#').upper()


def _excel_color(token: str) -> str:
    return design_token(token).lstrip('#').upper()


def _pdf_color(token: str):
    return colors.HexColor(design_token(token))


def _clean_hex(hex_val: Optional[str]) -> str:
    """Normalize hex color string to 6-char uppercase without #."""
    if not hex_val:
        return DEFAULT_ACCENT_HEX
    c = hex_val.strip().lstrip('#')
    if len(c) == 3:
        c = ''.join(ch * 2 for ch in c)
    if re.match(r'^[0-9a-fA-F]{6}$', c):
        return c.upper()
    return DEFAULT_ACCENT_HEX


def _tint_hex(hex_val: str, factor: float = 0.88) -> str:
    """Blend hex color towards pure white (factor = 0: color, factor = 1: white)."""
    clean = _clean_hex(hex_val)
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    r_tint = int(r + (255 - r) * factor)
    g_tint = int(g + (255 - g) * factor)
    b_tint = int(b + (255 - b) * factor)
    return f"{r_tint:02X}{g_tint:02X}{b_tint:02X}"


def _darken_hex(hex_val: str, factor: float = 0.25) -> str:
    """Darken hex color by scaling towards black."""
    clean = _clean_hex(hex_val)
    r = int(clean[0:2], 16)
    g = int(clean[2:4], 16)
    b = int(clean[4:6], 16)
    r_dark = int(r * (1.0 - factor))
    g_dark = int(g * (1.0 - factor))
    b_dark = int(b * (1.0 - factor))
    return f"{r_dark:02X}{g_dark:02X}{b_dark:02X}"


def _format_duration_display(duration_val) -> str:
    """Format decimal hours into clock format, e.g. 1.5 -> '1:30', 1.75 -> '1:45'."""
    if duration_val is None:
        return "-"
    if isinstance(duration_val, (int, float, Decimal)):
        val = float(duration_val)
        sign = "-" if val < -1e-9 else ""
        abs_val = abs(val)
        total_minutes = int(round(abs_val * 60))
        hours = total_minutes // 60
        minutes = total_minutes % 60
        return f"{sign}{hours}:{minutes:02d}"
    return f"{str(duration_val).replace('.', ':')}"


def _format_date_display(d: date) -> str:
    """Format date as DD.MM.YYYY."""
    return d.strftime("%d.%m.%Y")


def _format_clock(minutes: Optional[int]) -> str:
    """Minuten seit Mitternacht als HH:MM; Einträge ohne Uhrzeit bleiben '-'."""
    if minutes is None:
        return "-"
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _entry_columns(entry: Dict[str, Any], is_multi_profile: bool) -> List[str]:
    """Spalten einer Zeile, passend zu _column_headers."""
    columns = [
        _format_date_display(entry['date']),
        _format_clock(entry.get('start')),
        "offen" if entry.get('open') else _format_clock(entry.get('end')),
        _format_duration_display(entry['hours']),
        entry.get('title') or "",
    ]
    if is_multi_profile:
        columns.append(entry.get('profile_name', ''))
    return columns


def _column_headers(is_multi_profile: bool) -> List[str]:
    headers = ["Datum", "Start", "Ende", "Dauer", "Aufgabe"]
    return headers + ["Profil"] if is_multi_profile else headers


DURATION_COLUMN = 3


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to dynamically compute and print total page count."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(_pdf_color('export-text-muted'))

        # Footer line
        self.setStrokeColor(_pdf_color('export-border'))
        self.setLineWidth(0.5)
        self.line(40, 36, A4[0] - 40, 36)

        # Footer text (without emojis)
        left_text = f"Arbeitszeiten App - Export generiert am {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        page_str = f"Seite {self._pageNumber} von {page_count}"
        self.drawString(40, 24, left_text)
        self.drawRightString(A4[0] - 40, 24, page_str)
        self.restoreState()


def generate_excel_export(
    profile_names: List[str],
    monthly_data: List[Dict[str, Any]],
    user_name: str = "",
    lang: str = "de",
    accent_color: Optional[str] = None
) -> io.BytesIO:
    """
    Generate an Excel workbook containing the export data.
    Uses the profile's accent color for header accents and month separators.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Arbeitszeiten"
    ws.views.sheetView[0].showGridLines = True

    is_multi_profile = len(profile_names) > 1

    # Color calculations based on accent_color
    c_primary = _clean_hex(accent_color)
    c_header_bg = _darken_hex(c_primary, 0.15)
    c_month_bg = _tint_hex(c_primary, 0.88)
    c_month_fg = _darken_hex(c_primary, 0.25)
    c_zebra = _excel_color('export-row-alt')
    c_border = _excel_color('export-border')

    font_family = "Segoe UI"
    thin_border_side = Side(border_style="thin", color=c_border)
    border_cell = Border(left=thin_border_side, right=thin_border_side, top=thin_border_side, bottom=thin_border_side)
    border_top_thick = Border(top=Side(border_style="medium", color=c_primary), bottom=thin_border_side)

    # 1. Title Block
    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 10

    if is_multi_profile:
        sanitized_profiles = [sanitize_excel_cell(p) for p in profile_names]
        title_text = "Arbeitszeiten - Export mehrerer Profile"
        subtitle_text = f"Profile: {', '.join(sanitized_profiles)} | Erstellt: {datetime.now().strftime('%d.%m.%Y')}"
    else:
        profile_name = sanitize_excel_cell(profile_names[0]) if profile_names else "Profil"
        title_text = f"Arbeitszeiten - {profile_name}"
        subtitle_text = f"Benutzer: {sanitize_excel_cell(user_name)} | Erstellt: {datetime.now().strftime('%d.%m.%Y')}"

    ws["A1"] = title_text
    ws["A1"].font = Font(name=font_family, size=16, bold=True, color=c_primary)
    ws["A2"] = subtitle_text
    ws["A2"].font = Font(name=font_family, size=10, italic=True, color=_excel_color('export-text-muted'))

    # Column configuration
    headers = _column_headers(is_multi_profile)
    col_count = len(headers)
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=col_count)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=col_count)

    # 2. Table Column Headers
    header_row = 4
    ws.row_dimensions[header_row].height = 24

    for col_idx, h_text in enumerate(headers, start=1):
        cell = ws.cell(row=header_row, column=col_idx, value=h_text)
        cell.font = Font(name=font_family, size=11, bold=True, color=_excel_color('export-on-primary'))
        cell.fill = PatternFill(start_color=c_header_bg, end_color=c_header_bg, fill_type="solid")
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border_cell

    current_row = 5
    total_all_hours = Decimal('0')

    # 3. Monthly Blocks
    for month_info in monthly_data:
        m_name = month_info['month_name']
        year = month_info['year']
        entries = month_info['entries']
        m_total = month_info.get('total_hours', Decimal('0'))
        total_all_hours += m_total

        # Month Separator Row (No emojis)
        ws.row_dimensions[current_row].height = 22
        m_label = f"{m_name} {year}  (Gesamt: {_format_duration_display(m_total)})"

        for col_idx in range(1, col_count + 1):
            cell = ws.cell(row=current_row, column=col_idx)
            cell.fill = PatternFill(start_color=c_month_bg, end_color=c_month_bg, fill_type="solid")
            cell.border = border_cell

        ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=col_count)
        banner_cell = ws.cell(row=current_row, column=1, value=m_label)
        banner_cell.font = Font(name=font_family, size=11, bold=True, color=c_month_fg)
        banner_cell.alignment = Alignment(horizontal="center", vertical="center", indent=1)
        current_row += 1

        if not entries:
            ws.row_dimensions[current_row].height = 20
            ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=col_count)
            no_entry_cell = ws.cell(row=current_row, column=1, value="Keine Zeiteinträge in diesem Monat")
            no_entry_cell.font = Font(name=font_family, size=9, italic=True, color=_excel_color('export-text-muted'))
            no_entry_cell.alignment = Alignment(horizontal="center", vertical="center")
            for col_idx in range(1, col_count + 1):
                ws.cell(row=current_row, column=col_idx).border = border_cell
            current_row += 1
            continue

        # Rows in this month
        for r_idx, entry in enumerate(entries):
            ws.row_dimensions[current_row].height = 20
            row_fill = PatternFill(start_color=c_zebra, end_color=c_zebra, fill_type="solid") if (r_idx % 2 == 1) else PatternFill(fill_type=None)

            for col_idx, value in enumerate(_entry_columns(entry, is_multi_profile)):
                cell = ws.cell(row=current_row, column=col_idx + 1)
                cell.value = sanitize_excel_cell(value) if col_idx > DURATION_COLUMN else value
                cell.font = Font(name=font_family, size=10, bold=col_idx == DURATION_COLUMN)
                cell.alignment = Alignment(
                    horizontal="left" if col_idx > DURATION_COLUMN else "center",
                    vertical="center",
                    wrap_text=col_idx > DURATION_COLUMN,
                )
                cell.border = border_cell
                if row_fill.fill_type:
                    cell.fill = row_fill
            # Lange Titel umbrechen, statt sie abzuschneiden (Spalte fasst rund 48 Zeichen)
            ws.row_dimensions[current_row].height = 20 + 14 * (len(entry.get('title') or "") // 48)

            current_row += 1

    # Total Summary Row at bottom
    current_row += 1
    ws.row_dimensions[current_row].height = 24
    lbl_cell = ws.cell(row=current_row, column=1, value="Gesamtsumme aller Monate")
    lbl_cell.font = Font(name=font_family, size=11, bold=True, color=_excel_color('export-text'))
    lbl_cell.alignment = Alignment(horizontal="center", vertical="center")
    lbl_cell.border = border_top_thick

    for col_idx in range(2, col_count + 1):
        ws.cell(row=current_row, column=col_idx).border = border_top_thick
    ws.merge_cells(start_row=current_row, start_column=1, end_row=current_row, end_column=DURATION_COLUMN)
    total_cell = ws.cell(row=current_row, column=DURATION_COLUMN + 1, value=_format_duration_display(total_all_hours))
    total_cell.font = Font(name=font_family, size=12, bold=True, color=c_primary)
    total_cell.alignment = Alignment(horizontal="center", vertical="center")
    total_cell.border = border_top_thick

    # Auto-adjust column widths
    for col_idx, width in enumerate([14, 10, 10, 10, 48, 24][:col_count], start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def generate_pdf_export(
    profile_names: List[str],
    monthly_data: List[Dict[str, Any]],
    user_name: str = "",
    lang: str = "de",
    accent_color: Optional[str] = None
) -> io.BytesIO:
    """
    Generate a visually appealing PDF document containing the export data.
    Uses the profile's accent color for titles, borders and headers.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=40,
        bottomMargin=50
    )

    is_multi_profile = len(profile_names) > 1

    # Palette
    c_primary_hex = _clean_hex(accent_color)
    c_primary = colors.HexColor(f"#{c_primary_hex}")
    c_header_bg = colors.HexColor(f"#{_darken_hex(c_primary_hex, 0.15)}")
    c_month_bg = colors.HexColor(f"#{_tint_hex(c_primary_hex, 0.90)}")
    c_month_border = colors.HexColor(f"#{_tint_hex(c_primary_hex, 0.70)}")
    c_grand_total_bg = colors.HexColor(f"#{_tint_hex(c_primary_hex, 0.94)}")

    c_text_dark = _pdf_color('export-text')
    c_text_muted = _pdf_color('export-text-muted')
    c_row_alt = _pdf_color('export-row-alt')
    c_border = _pdf_color('export-border')

    pill = [float(design_token('export-radius'))] * 4

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        'ExportTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=c_primary,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'ExportSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13,
        textColor=c_text_muted,
        spaceAfter=15
    )

    month_heading_style = ParagraphStyle(
        'MonthHeading',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=c_primary
    )

    month_total_style = ParagraphStyle(
        'MonthTotal',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        alignment=1,  # Right aligned
        textColor=c_primary
    )

    cell_style = ParagraphStyle(
        'TableCell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=c_text_dark
    )

    cell_center = ParagraphStyle(
        'TableCellCenter',
        parent=cell_style,
        alignment=1
    )

    header_cell_style = ParagraphStyle(
        'HeaderCell',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=13,
        textColor=_pdf_color('export-on-primary')
    )
    header_cell_center = ParagraphStyle('HeaderCellCenter', parent=header_cell_style, alignment=1)

    story = []

    # Title & Header (No emojis)
    if is_multi_profile:
        escaped_profiles = [html.escape(p) for p in profile_names]
        main_title = "Arbeitszeiten-Übersicht"
        sub_info = f"<b>Profile:</b> {', '.join(escaped_profiles)} &nbsp;&bull;&nbsp; <b>Erstellt am:</b> {datetime.now().strftime('%d.%m.%Y')}"
    else:
        profile_name = html.escape(profile_names[0]) if profile_names else "Profil"
        main_title = f"Arbeitszeiten &ndash; {profile_name}"
        sub_info = f"<b>Benutzer:</b> {html.escape(user_name)} &nbsp;&bull;&nbsp; <b>Erstellt am:</b> {datetime.now().strftime('%d.%m.%Y')}"

    story.append(Paragraph(main_title, title_style))
    story.append(Paragraph(sub_info, subtitle_style))
    story.append(Spacer(1, 10))

    table_width = A4[0] - 80
    if is_multi_profile:
        col_widths = [table_width * share for share in (0.15, 0.1, 0.1, 0.1, 0.35, 0.2)]
    else:
        col_widths = [table_width * share for share in (0.17, 0.12, 0.12, 0.12, 0.47)]

    total_hours_all = Decimal('0')

    # Build monthly blocks
    for month_info in monthly_data:
        m_name = html.escape(str(month_info['month_name']))
        year = month_info['year']
        entries = month_info['entries']
        m_total = month_info.get('total_hours', Decimal('0'))
        total_hours_all += m_total

        month_block = []

        # Month header banner table (No emojis)
        month_banner_data = [
            [
                Paragraph(f"<b>{m_name} {year}</b>", month_heading_style),
                Paragraph(f"Monatssumme: <b>{_format_duration_display(m_total)}</b>", month_total_style)
            ]
        ]
        month_banner_table = Table(
            month_banner_data,
            colWidths=[table_width * 0.60, table_width * 0.40]
        )
        month_banner_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), c_month_bg),
            ('BOX', (0, 0), (-1, -1), 1, c_month_border),
            ('ROUNDEDCORNERS', pill),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (0, -1), 10),
            ('RIGHTPADDING', (-1, -1), (-1, -1), 10),
        ]))
        month_block.append(month_banner_table)
        month_block.append(Spacer(1, 4))

        if not entries:
            no_data = [[Paragraph("<i>Keine Zeiteinträge in diesem Monat vorhanden</i>", cell_center)]]
            no_table = Table(no_data, colWidths=[table_width])
            no_table.setStyle(TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('TOPPADDING', (0, 0), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ]))
            month_block.append(no_table)
            month_block.append(Spacer(1, 14))
            story.append(KeepTogether(month_block))
            continue

        # Table data
        t_data = [[
            Paragraph(text, header_cell_style if idx > DURATION_COLUMN else header_cell_center)
            for idx, text in enumerate(_column_headers(is_multi_profile))
        ]]
        for entry in entries:
            row = []
            for idx, value in enumerate(_entry_columns(entry, is_multi_profile)):
                value = html.escape(value)
                if idx == DURATION_COLUMN:
                    value = f"<b>{value}</b>"
                row.append(Paragraph(value, cell_style if idx > DURATION_COLUMN else cell_center))
            t_data.append(row)

        t = Table(t_data, colWidths=col_widths, repeatRows=1)
        t_style = [
            ('BACKGROUND', (0, 0), (-1, 0), c_header_bg),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, c_border),
        ]
        # Alternating row colors
        for r in range(1, len(t_data)):
            if r % 2 == 0:
                t_style.append(('BACKGROUND', (0, r), (-1, r), c_row_alt))

        t.setStyle(TableStyle(t_style))
        month_block.append(t)
        month_block.append(Spacer(1, 14))

        story.extend(month_block)

    # Grand total box at the end
    story.append(Spacer(1, 10))
    summary_data = [
        [
            Paragraph("<b>Gesamtsumme aller Monate</b>", ParagraphStyle('SumLbl', fontName='Helvetica-Bold', fontSize=11, textColor=c_text_dark)),
            Paragraph(f"<b>{_format_duration_display(total_hours_all)}</b>", ParagraphStyle('SumVal', fontName='Helvetica-Bold', fontSize=13, alignment=1, textColor=c_primary))
        ]
    ]
    summary_table = Table(summary_data, colWidths=[table_width * 0.60, table_width * 0.40])
    summary_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1, c_primary),
        ('ROUNDEDCORNERS', pill),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('BACKGROUND', (0, 0), (-1, -1), c_grand_total_bg),
    ]))
    story.append(summary_table)

    doc.build(story, canvasmaker=NumberedCanvas)
    buf.seek(0)
    return buf
