"""Session-only resume creation and editing workspace."""

from __future__ import annotations

import hashlib
import re
from html import escape

import streamlit as st

from app.services.resume_service import ResumeService
from app.utils.errors import ApplicationError
from reports.resume_pdf_renderer import ResumePdfRenderer
from services.resume_builder_service import (
    ResumeDraft,
    build_contact_line,
    build_resume_sections,
    extract_contact_from_text,
    extract_name_from_text,
    review_resume_draft,
    split_existing_resume,
)

_EXISTING_TEXT_KEY = "resume_builder_existing_text"
_EXISTING_FINGERPRINT_KEY = "resume_builder_existing_fingerprint"
_TEMPLATES = ("Classic", "Modern", "Compact")
_TEMPLATE_DESC = {
    "Classic": "Traditional — dark headings, clean hierarchy.",
    "Modern": "Modern — navy accent, bolder name.",
    "Compact": "Compact — tighter spacing, fits more content.",
}
_ATS_EXPORT_NOTE = (
    "Single-column PDF with selectable text, designed for ATS readability. Parsing varies; "
    "follow the employer's file-format requirements."
)
_STATUS_ICON = {"Complete": "", "Add detail": "", "Consider": ""}


def render_resume_builder(resume_service: ResumeService) -> None:
    """Render guided resume-building and existing-resume editing flows."""
    st.markdown('<div class="section-eyebrow">Resume workspace</div>', unsafe_allow_html=True)
    st.title("Create or refine your resume")
    st.write("The builder formats your content; it does not generate or verify claims.")
    with st.container(border=True):
        st.markdown("**Privacy**")
        st.caption(
            "Your draft stays in this session. It is not sent to AI or stored in the database."
        )

    build_tab, edit_tab = st.tabs(["Create a resume", "Edit an existing resume"] )
    with build_tab:
        _render_builder()
    with edit_tab:
        _render_editor(resume_service)


def _render_builder() -> None:
    profile_tab, education_tab, experience_tab, review_tab = st.tabs(
        ["👤 Contact & summary", "🎓 Education & skills", "💼 Experience & projects", "👁️ Review & export"]
    )
    with profile_tab:
        st.markdown("### Personal details")
        st.caption("This information appears at the top of your resume.")
        name_col, role_col = st.columns(2)
        with name_col:
            full_name = st.text_input("Full name *", key="resume_builder_name", max_chars=120,
                                      placeholder="e.g. Priya Sharma")
        with role_col:
            target_role = st.text_input(
                "Target role (optional)",
                key="resume_builder_target_role",
                max_chars=120,
                placeholder="e.g. Junior Data Analyst",
            )

        contact_col, phone_col = st.columns(2)
        with contact_col:
            email = st.text_input("Email *", key="resume_builder_email", max_chars=254,
                                  placeholder="you@example.com")
        with phone_col:
            phone = st.text_input("Phone (optional)", key="resume_builder_phone", max_chars=40,
                                  placeholder="+91 98765 43210")
        location_col, linkedin_col = st.columns(2)
        with location_col:
            location = st.text_input(
                "Location (optional)", key="resume_builder_location", max_chars=120,
                placeholder="City, State"
            )
        with linkedin_col:
            linkedin = st.text_input(
                "LinkedIn URL (optional)", key="resume_builder_linkedin", max_chars=250,
                placeholder="linkedin.com/in/your-name"
            )
        portfolio = st.text_input(
            "Portfolio or GitHub URL (optional)",
            key="resume_builder_portfolio",
            max_chars=250,
            placeholder="github.com/your-username",
        )
        st.markdown("---")
        st.markdown("### Professional summary")
        st.caption("2–4 sentences covering your background, key skills, and career goal.")
        summary = st.text_area(
            "Professional summary",
            key="resume_builder_summary",
            max_chars=1500,
            height=130,
            placeholder=(
                "Third-year Computer Science student with hands-on experience in Python and "
                "web development. Built an AI-powered resume analyser and contributed to "
                "open-source projects. Seeking a software engineering role where I can apply "
                "my backend and data skills."
            ),
            help="Use specific, supportable details. Avoid generic phrases like 'hard-working'.",
            label_visibility="collapsed",
        )

    with education_tab:
        st.markdown("### Education")
        st.caption(
            "Format: **Degree | Institution | Year** then bullet points for achievements.\n\n"
            "Example:\n```\nBSc Computer Science | Example University | 2023 - 2026\n"
            "• CGPA: 9.1/10.0\n• Relevant coursework: Machine Learning, Databases\n```"
        )
        education = st.text_area(
            "Education",
            key="resume_builder_education",
            max_chars=4000,
            height=200,
            placeholder=(
                "BSc Computer Science | Example University | 2023 - 2026\n"
                "• CGPA: 9.1/10.0\n"
                "• Relevant coursework: Machine Learning, Databases, OS"
            ),
            help="Most recent qualification first.",
            label_visibility="collapsed",
        )
        st.markdown("### Skills")
        st.caption(
            "Group by category for ATS readability.\n\n"
            "Example:\n```\nLanguages: Python, Java, SQL\nTools: Git, VS Code, Postman\n"
            "Frameworks: Streamlit, FastAPI\n```"
        )
        skills = st.text_area(
            "Skills",
            key="resume_builder_skills",
            max_chars=2500,
            height=150,
            placeholder=(
                "Languages: Python, Java, SQL\n"
                "Tools: Git, VS Code, Postman\n"
                "Frameworks: Streamlit, FastAPI"
            ),
            help="Only list skills you can explain or demonstrate.",
            label_visibility="collapsed",
        )

    with experience_tab:
        st.caption(
            "No formal job? Include internships, volunteering, leadership, or campus roles — "
            "they all count as experience."
        )
        st.markdown("### Experience, volunteering, or leadership")
        st.caption(
            "Format: **Role | Organisation | Dates** then bullet points.\n\n"
            "Example:\n```\nData Intern | Sample Corp | Jun 2025 - Aug 2025\n"
            "• Automated 12 weekly reports, saving 3 hours/week\n"
            "• Built a Python dashboard used by 5 analysts\n```"
        )
        experience = st.text_area(
            "Experience",
            key="resume_builder_experience",
            max_chars=6000,
            height=200,
            placeholder=(
                "Data Intern | Sample Corp | Jun 2025 - Aug 2025\n"
                "• Automated 12 weekly reports, saving 3 hours/week\n"
                "• Built a Python dashboard used by 5 analysts\n\n"
                "Campus Mantri | GeeksforGeeks | 2024 - 2026\n"
                "• Organised 4 coding workshops attended by 80+ students"
            ),
            help="Lead each bullet with an action verb. Add a result where truthful.",
            label_visibility="collapsed",
        )
        st.markdown("### Projects")
        st.caption(
            "Format: **Project name | Tools | Dates** then bullet points.\n\n"
            "Example:\n```\nAI Resume Analyser | Python, Streamlit, Gemini | 2025\n"
            "• Parses resumes, matches jobs, and exports PDF reports\n"
            "• Deployed on Streamlit Cloud; 50+ test users\n```"
        )
        projects = st.text_area(
            "Projects",
            key="resume_builder_projects",
            max_chars=6000,
            height=200,
            placeholder=(
                "AI Resume Analyser | Python, Streamlit, Gemini | 2025\n"
                "• Parses resumes, matches jobs, and exports PDF reports\n"
                "• Deployed on Streamlit Cloud\n\n"
                "Tic Tac Toe Web Game | HTML, CSS, JavaScript | 2024\n"
                "• Implemented 3 difficulty levels with state management"
            ),
            help="Coursework and personal projects are strong evidence for early-career roles.",
            label_visibility="collapsed",
        )
        st.markdown("### Certifications, awards, or activities (optional)")
        certifications = st.text_area(
            "Certifications",
            key="resume_builder_certifications",
            max_chars=3000,
            height=120,
            placeholder=(
                "Google Data Analytics Certificate | Coursera | 2025\n"
                "IEEE Workshop Coordinator — Engineering Your Future | 2024"
            ),
            label_visibility="collapsed",
        )

    draft = ResumeDraft(
        full_name=full_name,
        email=email,
        phone=phone,
        location=location,
        target_role=target_role,
        linkedin=linkedin,
        portfolio=portfolio,
        summary=summary,
        education=education,
        skills=skills,
        experience=experience,
        projects=projects,
        certifications=certifications,
    )
    sections = build_resume_sections(draft)
    completeness, checks = review_resume_draft(draft)

    with review_tab:
        _render_review(draft, sections, completeness, checks)


def _render_review(
    draft: ResumeDraft,
    sections: list[tuple[str, str]],
    completeness: int,
    checks: list[tuple[str, str, str]],
) -> None:
    if not sections:
        st.info(
            "Fill in at least one section (Summary, Education, Experience, Projects, or Skills) "
            "to see your resume preview and PDF download here."
        )
        return

    # Completeness bar at the top
    bar_color = "#16a34a" if completeness == 100 else "#2563eb" if completeness >= 50 else "#dc2626"
    st.markdown(
        f"""
        <div style="margin-bottom:0.5rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
                <span style="font-weight:600;font-size:0.95rem;">Resume completeness</span>
                <span style="font-weight:700;font-size:1rem;color:{bar_color};">{completeness}%</span>
            </div>
            <div style="background:#e5e7eb;border-radius:999px;height:8px;">
                <div style="background:{bar_color};width:{completeness}%;height:8px;border-radius:999px;transition:width .4s;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Quick checks as compact badges
    badge_parts = []
    for label, status, _ in checks:
        icon = _STATUS_ICON.get(status, "")
        badge_color = "#dcfce7" if status == "Complete" else "#fef9c3" if status == "Consider" else "#fee2e2"
        text_color = "#166534" if status == "Complete" else "#713f12" if status == "Consider" else "#991b1b"
        badge_parts.append(
            f'<span style="background:{badge_color};color:{text_color};padding:2px 8px;'
            f'border-radius:999px;font-size:0.78rem;white-space:nowrap;">{icon} {label}</span>'
        )
    st.markdown(
        '<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:1rem;">'
        + "".join(badge_parts)
        + "</div>",
        unsafe_allow_html=True,
    )

    if completeness < 100:
        with st.expander("📋 Section tips", expanded=False):
            for label, status, suggestion in checks:
                if status != "Complete":
                    icon = _STATUS_ICON.get(status, "")
                    st.markdown(f"**{icon} {label}** — {suggestion}")

    st.markdown("---")
    _render_export(draft, sections)


def _render_export(draft: ResumeDraft, sections: list[tuple[str, str]]) -> None:
    _render_export_and_preview(
        draft.full_name,
        draft.target_role,
        build_contact_line(draft),
        sections,
        template_key="resume_builder_template",
        download_key="download_built_resume",
        file_name="resume.pdf",
    )


def _render_export_and_preview(
    name: str,
    target_role: str,
    contact_line: str,
    sections: list[tuple[str, str]],
    *,
    template_key: str,
    download_key: str,
    file_name: str,
    download_label: str = "⬇️ Download PDF",
) -> None:
    template_col, download_col = st.columns([2, 1])
    with template_col:
        template = st.selectbox(
            "Resume layout",
            options=_TEMPLATES,
            key=template_key,
            help="All layouts use a single column and selectable text — ATS friendly.",
        )
        st.caption(_TEMPLATE_DESC[template])
    pdf_bytes = ResumePdfRenderer().render(
        name,
        contact_line,
        sections,
        template=template,
        subtitle=target_role,
    )
    with download_col:
        st.markdown("#### Export")
        st.download_button(
            download_label,
            data=pdf_bytes,
            file_name=file_name,
            mime="application/pdf",
            type="primary",
            key=download_key,
            use_container_width=True,
        )
        st.caption(_ATS_EXPORT_NOTE)

    _render_preview(name, target_role, contact_line, sections, template=template)


def _render_editor(resume_service: ResumeService) -> None:
    st.subheader("Edit your existing resume")
    st.caption(
        "Upload a PDF or DOCX to extract its text, or paste text directly. "
        "The original layout is not retained — review the text before exporting."
    )
    uploaded_file = st.file_uploader(
        "Upload an existing resume",
        type=["pdf", "docx"],
        key="resume_builder_upload",
        help="Text is extracted locally in this session. No AI call is made.",
    )

    if uploaded_file is not None:
        content = uploaded_file.getvalue()
        fingerprint = hashlib.sha256(content).hexdigest()
        if st.session_state.get(_EXISTING_FINGERPRINT_KEY) != fingerprint:
            st.session_state[_EXISTING_FINGERPRINT_KEY] = fingerprint
            st.session_state[_EXISTING_TEXT_KEY] = ""
            st.session_state["resume_builder_editor_revision"] = (
                st.session_state.get("resume_builder_editor_revision", 0) + 1
            )
            try:
                parsed = resume_service.parse(uploaded_file.name, content)
            except ApplicationError as exc:
                st.error(exc.user_message)
            else:
                st.session_state[_EXISTING_TEXT_KEY] = parsed.text
                st.success("Resume text extracted. Review and edit it below, then download.")

    if _EXISTING_TEXT_KEY not in st.session_state:
        st.session_state[_EXISTING_TEXT_KEY] = ""
    revision = st.session_state.get("resume_builder_editor_revision", 0)
    edited_text = st.text_area(
        "Resume text",
        key=f"resume_builder_editor_{revision}",
        value=st.session_state[_EXISTING_TEXT_KEY],
        height=360,
        max_chars=resume_service.max_resume_chars,
        placeholder=(
            "Upload a PDF or DOCX above, or paste your existing resume text here to edit it.\n\n"
            "Use | to separate fields: Role | Organisation | Dates\n"
            "Use • or - at the start of a line for bullet points."
        ),
    )
    st.session_state[_EXISTING_TEXT_KEY] = edited_text

    sections = split_existing_resume(edited_text)
    if not sections:
        st.caption("Add resume text above to see a preview and download your formatted PDF.")
        return

    detected_name = extract_name_from_text(edited_text)
    detected_contact = extract_contact_from_text(edited_text)
    _render_export_and_preview(
        detected_name,
        "",
        detected_contact,
        sections,
        template_key="resume_builder_edit_template",
        download_key="download_edited_resume",
        file_name="edited_resume.pdf",
        download_label="⬇️ Download edited resume as PDF",
    )


_URL_HTML_RE = re.compile(
    r"(https?://[^\s<>\"'\)]+|(?:www\.|linkedin\.com/|github\.com/|codolio\.com/)[^\s<>\"'\)]+)",
    re.IGNORECASE,
)
_EMAIL_HTML_RE = re.compile(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")


def _html_linkify(text: str) -> str:
    safe = escape(text)

    def _url_sub(m: re.Match) -> str:
        url = m.group(0).rstrip(".,;")
        href = url if url.startswith(("http://", "https://")) else f"https://{url}"
        return (
            f'<a href="{href}" target="_blank" rel="noopener noreferrer" '
            f'style="color:#2563eb;text-decoration:underline;">{url}</a>'
        )

    def _email_sub(m: re.Match) -> str:
        email = m.group(0)
        return (
            f'<a href="mailto:{email}" '
            f'style="color:#2563eb;text-decoration:underline;">{email}</a>'
        )

    safe = _URL_HTML_RE.sub(_url_sub, safe)
    safe = _EMAIL_HTML_RE.sub(_email_sub, safe)
    return safe


def _render_preview(
    name: str,
    target_role: str,
    contact_line: str,
    sections: list[tuple[str, str]],
    *,
    template: str = "Classic",
) -> None:
    accent = {"Classic": "#111827", "Modern": "#1E3A8A", "Compact": "#111827"}.get(template, "#111827")
    st.markdown("#### 👁️ Resume preview")
    st.caption("This is a live preview. The downloaded PDF may differ slightly in spacing.")
    with st.container(border=True):
        # Header
        st.markdown(
            f"""
            <div style="border-left:4px solid {accent};padding-left:0.75rem;margin-bottom:0.5rem;">
                <div style="font-size:1.5rem;font-weight:800;color:#111827;line-height:1.2;">
                    {escape(name.strip() or "Your Name")}
                </div>
                {"" if not target_role.strip() else
                 f'<div style="font-size:1rem;font-weight:600;color:{accent};margin-top:2px;">'
                 f'{escape(target_role.strip())}</div>'}
            </div>
            """,
            unsafe_allow_html=True,
        )
        if contact_line.strip():
            st.markdown(
                f'<div style="color:#4B5563;font-size:0.85rem;margin-bottom:0.6rem;'
                f'border-bottom:1px solid #e5e7eb;padding-bottom:0.5rem;">'
                f'{_html_linkify(contact_line.strip())}</div>',
                unsafe_allow_html=True,
            )

        for heading, content in sections:
            sec_parts = [
                '<div style="margin-top:0.75rem;">',
                (
                    f'<div style="font-weight:700;font-size:0.82rem;letter-spacing:.08em;'
                    f'text-transform:uppercase;color:{accent};border-bottom:1.5px solid {accent};'
                    f'padding-bottom:2px;margin-bottom:6px;">{escape(heading)}</div>'
                ),
            ]
            for line in content.strip().split("\n"):
                stripped = line.strip()
                if not stripped:
                    continue
                if stripped.startswith(("•", "-", "–", "▪", "■", "*", "·", "◦")):
                    bullet_text = stripped.lstrip("•-–▪■*·◦ ")
                    sec_parts.append(
                        f'<div style="display:flex;gap:6px;padding-left:4px;'
                        f'line-height:1.6;font-size:0.88rem;color:#1a1a1a;margin-bottom:1px;">'
                        f'<span style="flex-shrink:0;color:{accent};">•</span>'
                        f'<span>{_html_linkify(bullet_text)}</span></div>'
                    )
                elif "|" in stripped:
                    parts = [p.strip() for p in stripped.split("|") if p.strip()]
                    if len(parts) >= 2:
                        rest = " &nbsp;·&nbsp; ".join(escape(p) for p in parts[1:])
                        sec_parts.append(
                            f'<div style="line-height:1.6;font-size:0.88rem;margin-bottom:2px;">'
                            f'<span style="font-weight:600;color:#111827;">{escape(parts[0])}</span>'
                            f'&nbsp;<span style="color:#6b7280;font-size:0.82rem;">{rest}</span></div>'
                        )
                    else:
                        sec_parts.append(
                            f'<div style="line-height:1.6;font-size:0.88rem;color:#1a1a1a;">'
                            f'{_html_linkify(stripped)}</div>'
                        )
                else:
                    sec_parts.append(
                        f'<div style="line-height:1.6;font-size:0.88rem;color:#1a1a1a;margin-bottom:1px;">'
                        f'{_html_linkify(stripped)}</div>'
                    )
            sec_parts.append("</div>")
            st.markdown("".join(sec_parts), unsafe_allow_html=True)
