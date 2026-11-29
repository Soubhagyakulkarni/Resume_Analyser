"""Render user-authored resume content as a single-column, text-based PDF.

Target format: professional LaTeX-style resume — name in ALL CAPS, section headings in
ALL CAPS with thick underline, two-column skill rows, entry header bold+right-aligned date.
"""

import re
from io import BytesIO
from typing import ClassVar
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)
from reportlab.platypus.tables import Table, TableStyle

# Matches URLs and domain links
_URL_RE = re.compile(
    r"(https?://[^\s<>\"'\)]+|(?:www\.|linkedin\.com/|github\.com/|codolio\.com/)[^\s<>\"'\)]+)",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")

# Known skill categories that may appear adjacent to skills in extracted text
_KNOWN_SKILL_CATS = (
    "programming languages",
    "programming language",
    "tools and technologies",
    "tools & technologies",
    "core computer science",
    "frontend",
    "backend",
    "databases",
    "database",
    "frameworks & tools",
    "frameworks and tools",
    "frameworks",
    "libraries",
    "web technologies",
    "cloud & devops",
    "cloud",
    "devops",
    "languages",
    "technical skills",
    "operating systems",
    "certifications",
    "soft skills",
    "web",
    "tools",
    "computer science",
    "programming",
)

# Date pattern for entry lines ending with years/months (e.g. 2024 - 2028, Jun 2024 - Aug 2024, Expected 2027)
_MONTH_RE = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
_DATE_TOKEN = rf"(?:(?:Expected\s+)?(?:19|20)\d{{2}}|{_MONTH_RE}\s+(?:19|20)\d{{2}}|Present|Current|Ongoing)"
_DATE_VALUE_RE = re.compile(
    rf"^(?:{_DATE_TOKEN})(?:\s*(?:[\-–—]|\bto\b)\s*{_DATE_TOKEN})?$",
    re.IGNORECASE,
)
_DATE_SUFFIX_RE = re.compile(
    rf"^(.*?)\s*\b({_DATE_TOKEN}(?:\s*(?:[\-–—]|\bto\b)\s*{_DATE_TOKEN})?)\s*$",
    re.IGNORECASE,
)


def _linkify(text: str) -> str:
    """Escape text for ReportLab XML, then wrap URLs and emails in active <a> tags."""
    safe = escape(text)

    def _url_sub(m: re.Match) -> str:
        url = m.group(0).rstrip(".,;")
        href = url if url.startswith(("http://", "https://")) else f"https://{url}"
        return f'<a href="{href}" color="#0B57D0"><u>{url}</u></a>'

    def _email_sub(m: re.Match) -> str:
        email = m.group(0)
        return f'<a href="mailto:{email}" color="#0B57D0"><u>{email}</u></a>'

    safe = _URL_RE.sub(_url_sub, safe)
    safe = _EMAIL_RE.sub(_email_sub, safe)
    return safe


def _format_skill_line(line: str) -> str:
    """Detect and format skill categories cleanly as bold prefixes."""
    stripped = line.strip().lstrip("•-–▪■*·◦\ufffd ").strip()
    lower = stripped.lower()
    for cat in _KNOWN_SKILL_CATS:
        if lower.startswith(cat):
            rest = stripped[len(cat):].lstrip(": –-|")
            cat_display = stripped[:len(cat)]
            if rest:
                return f"<b>{escape(cat_display)}:</b> {_linkify(rest.strip())}"
            return f"<b>{escape(cat_display)}</b>"

    # Pattern: "Category: Skills" or "Category - Skills"
    m = re.match(r"^([^:–|]{2,35})[:–|]\s*(.+)$", stripped)
    if m:
        return f"<b>{escape(m.group(1).strip())}:</b> {_linkify(m.group(2).strip())}"

    return _linkify(stripped)


_BULLET_PREFIXES = ("•", "-", "–", "▪", "■", "*", "·", "◦", "\ufffd")


def _make_entry_row(
    left_html: str,
    right_text: str,
    left_style: ParagraphStyle,
    right_style: ParagraphStyle,
    usable_width: float,
) -> Table:
    """Build a two-column entry header row with right-aligned date and balanced column widths."""
    date_ratio = 0.20 if len(right_text) <= 13 else 0.27
    tbl = Table(
        [[Paragraph(left_html, left_style), Paragraph(_linkify(right_text), right_style)]],
        colWidths=[usable_width * (1.0 - date_ratio), usable_width * date_ratio],
        hAlign="LEFT",
    )
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tbl


def _contact_lines(contact_line: str) -> list[list[str]]:
    parts = [part.strip() for part in re.split(r"\s*\|\s*", contact_line) if part.strip()]
    return [parts[index : index + 3] for index in range(0, len(parts), 3)]


class ResumePdfRenderer:
    """Create a printable, single-column, text-based resume PDF.

    Matches the target professional format:
    - Name in ALL CAPS, large, left-aligned
    - Contact details on lines below name, muted
    - Section headings ALL CAPS with thick bottom rule
    - Entry header: bold role (left) + muted date (right) on same line
    - Org/institution on its own line below entry header
    - Bullet points with standard bullet character
    - Skills: bold category label followed by values
    """

    _TEMPLATES: ClassVar[dict[str, tuple[str, int, float]]] = {
        # accent_color, name_font_size, margin_inches
        "Classic": ("#111827", 18, 0.65),
        "Modern": ("#1E3A8A", 18, 0.65),
        "Compact": ("#111827", 16, 0.55),
    }

    def render(
        self,
        name: str,
        contact_line: str,
        sections: list[tuple[str, str]],
        template: str = "Classic",
        subtitle: str = "",
    ) -> bytes:
        accent, name_size, margin = self._TEMPLATES.get(
            template, self._TEMPLATES["Classic"]
        )
        compact = template == "Compact"
        body_size = 10 if compact else 10.5
        body_leading = body_size + 3.5

        output = BytesIO()
        document = SimpleDocTemplate(
            output,
            pagesize=A4,
            rightMargin=margin * inch,
            leftMargin=margin * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
            title=name.strip() or "Resume",
            author="",
        )
        styles = getSampleStyleSheet()
        accent_color = colors.HexColor(accent)
        text_color = colors.HexColor("#111827")
        muted_color = colors.HexColor("#4B5563")
        line_color = colors.HexColor("#111827")

        usable_width = (
            A4[0] - 2 * margin * inch
        )

        name_style = ParagraphStyle(
            "ResumeName",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=name_size,
            leading=name_size + 5,
            textColor=text_color,
            alignment=TA_LEFT,
            spaceAfter=1,
            spaceBefore=0,
        )
        contact_style = ParagraphStyle(
            "ResumeContact",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=12.5,
            textColor=muted_color,
            alignment=TA_LEFT,
            spaceAfter=1,
        )
        section_heading_style = ParagraphStyle(
            "ResumeSectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=text_color,
            spaceBefore=10,
            spaceAfter=0,
            keepWithNext=True,
        )
        body_style = ParagraphStyle(
            "ResumeBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=body_size,
            leading=body_leading,
            textColor=text_color,
            alignment=TA_LEFT,
            spaceAfter=1.5,
        )
        entry_title_style = ParagraphStyle(
            "ResumeEntryTitle",
            parent=body_style,
            fontName="Helvetica-Bold",
            fontSize=body_size,
            leading=body_leading,
            spaceAfter=0,
            keepWithNext=True,
        )
        entry_date_style = ParagraphStyle(
            "ResumeEntryDate",
            parent=body_style,
            fontName="Helvetica",
            fontSize=body_size,
            leading=body_leading,
            textColor=muted_color,
            alignment=TA_RIGHT,
            spaceAfter=0,
        )
        entry_org_style = ParagraphStyle(
            "ResumeEntryOrg",
            parent=body_style,
            fontName="Helvetica-Oblique",
            fontSize=body_size,
            leading=body_leading,
            textColor=muted_color,
            spaceAfter=1.5,
            keepWithNext=True,
        )
        bullet_style = ParagraphStyle(
            "ResumeBullet",
            parent=body_style,
            bulletIndent=4,
            leftIndent=16,
            firstLineIndent=0,
            spaceBefore=0,
            spaceAfter=2,
            alignment=TA_LEFT,
        )
        # Sort sections: Education → Skills → Projects → Experience → others
        _ORDER = ["profile", "summary", "education", "skills", "projects", "experience", "certifications", "leadership", "awards"]
        order_index = {n: i for i, n in enumerate(_ORDER)}
        sections = sorted(sections, key=lambda tup: order_index.get(tup[0].strip().lower(), 999))

        story: list = []
        display_name = name.strip().upper() if name.strip() else "RESUME"
        story.append(Paragraph(escape(display_name), name_style))

        # Optional target role subtitle (smaller, accent colour)
        if subtitle.strip():
            role_style = ParagraphStyle(
                "ResumeSubtitle",
                parent=styles["Normal"],
                fontName="Helvetica-Bold",
                fontSize=body_size,
                leading=body_leading,
                textColor=accent_color,
                alignment=TA_LEFT,
                spaceAfter=1,
            )
            story.append(Paragraph(escape(subtitle.strip()), role_style))

        # Contact lines (max 3 items per row, separated by ·)
        if contact_line.strip():
            for chunk in _contact_lines(contact_line):
                contact_parts = "  ·  ".join(_linkify(part) for part in chunk)
                story.append(Paragraph(contact_parts, contact_style))

        # Header rule — thick
        story.append(Spacer(1, 3))
        story.append(HRFlowable(
            width="100%",
            thickness=1.5,
            color=line_color,
            spaceBefore=1,
            spaceAfter=4,
        ))

        # ── Sections ──────────────────────────────────────────────────────────
        for heading, content in sections:
            clean_heading = heading.strip()
            if not clean_heading:
                continue

            # Section heading in ALL CAPS
            story.append(
                Paragraph(escape(clean_heading.upper()), section_heading_style)
            )
            story.append(HRFlowable(
                width="100%",
                thickness=1.0,
                color=line_color,
                spaceBefore=2,
                spaceAfter=4,
            ))

            raw_body = content.strip()
            if not raw_body:
                story.append(Paragraph("Not provided.", body_style))
                continue

            is_skills = any(
                k in clean_heading.lower() for k in ("skill", "technical", "competenc")
            )
            is_prose_section = any(
                k in clean_heading.lower()
                for k in ("summary", "profile", "objective", "about")
            )

            lines = raw_body.split("\n")
            i = 0
            while i < len(lines):
                stripped = lines[i].strip()
                if not stripped:
                    story.append(Spacer(1, 2))
                    i += 1
                    continue

                # ── Skills section ──
                if is_skills:
                    skill_text = _format_skill_line(stripped)
                    if skill_text:
                        story.append(Paragraph(skill_text, body_style))
                    i += 1
                    continue

                # ── Bullet items (merge wrapped continuation lines) ──
                if stripped.startswith(_BULLET_PREFIXES):
                    bullet_body = stripped.lstrip("•-–▪■*·◦\ufffd ").strip()
                    while i + 1 < len(lines):
                        nxt = lines[i + 1].strip()
                        if (
                            not nxt
                            or nxt.startswith(_BULLET_PREFIXES)
                            or "|" in nxt
                            or _DATE_SUFFIX_RE.match(nxt)
                        ):
                            break
                        if not bullet_body.endswith((".", "!", "?", ":")) or nxt[0].islower():
                            bullet_body = f"{bullet_body} {nxt}"
                            i += 1
                        else:
                            break
                    if bullet_body:
                        story.append(
                            Paragraph(_linkify(bullet_body), bullet_style, bulletText="•")
                        )
                    i += 1
                    continue

                # ── Entry header: "Role | Org | Dates" or "Role | Dates" ──
                if "|" in stripped:
                    parts = [p.strip() for p in stripped.split("|") if p.strip()]
                    if len(parts) >= 2:
                        date_candidate = parts[-1]
                        is_date = bool(_DATE_VALUE_RE.match(date_candidate))
                        if is_date:
                            role = parts[0]
                            date = parts[-1]
                            orgs = parts[1:-1]
                            story.append(
                                _make_entry_row(
                                    f"<b>{_linkify(role)}</b>",
                                    date,
                                    entry_title_style,
                                    entry_date_style,
                                    usable_width,
                                )
                            )
                            for org in orgs:
                                story.append(Paragraph(_linkify(org), entry_org_style))
                        else:
                            # No date — treat first part as bold title, rest as org
                            story.append(
                                Paragraph(f"<b>{_linkify(parts[0])}</b>", entry_title_style)
                            )
                            for org in parts[1:]:
                                story.append(Paragraph(_linkify(org), entry_org_style))
                        i += 1
                        continue

                # ── Entry with trailing year/date (no pipe) ──
                if not is_prose_section:
                    date_match = _DATE_SUFFIX_RE.match(stripped)
                    if date_match and len(date_match.group(1).strip()) > 3:
                        left_text = date_match.group(1).strip().rstrip("|,-– ")
                        right_text = date_match.group(2).strip()
                        if left_text and not left_text.endswith("."):
                            story.append(
                                _make_entry_row(
                                    f"<b>{_linkify(left_text)}</b>",
                                    right_text,
                                    entry_title_style,
                                    entry_date_style,
                                    usable_width,
                                )
                            )
                            i += 1
                            continue

                # ── Regular body line ──
                story.append(Paragraph(_linkify(stripped), body_style))
                i += 1

        document.build(story)
        return output.getvalue()
