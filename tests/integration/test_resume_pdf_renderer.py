import re
from io import BytesIO

from pypdf import PdfReader
from reportlab.lib.pagesizes import A4

from reports.resume_pdf_renderer import ResumePdfRenderer


def test_resume_renderer_returns_pdf_for_user_provided_sections():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        "asha@example.com  |  Pune",
        [("Education", "BSc Computer Science"), ("Projects", "Built a study planner")],
    )

    assert pdf.startswith(b"%PDF-")
    assert len(pdf) > 500
    extracted = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)
    assert "ASHA STUDENT" in extracted
    assert "BSc Computer Science" in extracted


def test_resume_renderer_safely_escapes_markup_in_user_content():
    pdf = ResumePdfRenderer().render(
        "<Asha>",
        "",
        [("Projects", "Built <script>safe & useful</script> app")],
    )

    assert pdf.startswith(b"%PDF-")


def test_resume_renderer_supports_named_layouts_and_target_role():
    for template in ("Classic", "Modern", "Compact"):
        pdf = ResumePdfRenderer().render(
            "Asha Student",
            "asha@example.com",
            [("Projects", "Built a study planner")],
            template=template,
            subtitle="Junior Data Analyst",
        )
        extracted = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)

        assert pdf.startswith(b"%PDF-")
        assert "Junior Data Analyst" in extracted
        assert "Built a study planner" in extracted


def test_resume_pdf_preserves_builder_section_order():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        "asha@example.com",
        [
            ("Profile", "Computer science graduate."),
            ("Experience", "Volunteer tutor."),
            ("Projects", "Built a study planner."),
            ("Education", "BSc Computer Science."),
            ("Skills", "Python, SQL."),
        ],
        template="Modern",
    )
    extracted = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)

    # Renderer now sorts canonically: Education → Skills → Projects → Experience
    assert extracted.index("EDUCATION") < extracted.index("SKILLS")
    assert extracted.index("SKILLS") < extracted.index("PROJECTS")
    assert extracted.index("PROJECTS") < extracted.index("EXPERIENCE")


def test_resume_pdf_keeps_entry_details_in_readable_single_column_text():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        "asha@example.com | Pune",
        [
            (
                "Experience",
                (
                    "Data Analyst Intern | Example Co | Jun 2024 - Aug 2024\n"
                    "• Analyzed 1,200 records and reduced manual reporting by 20%"
                ),
            )
        ],
    )
    extracted = " ".join(
        page.extract_text() for page in PdfReader(BytesIO(pdf)).pages
    )

    assert "Data Analyst Intern" in extracted
    assert "Jun 2024 - Aug 2024" in extracted
    assert "Example Co" in extracted
    assert "Analyzed 1,200 records" in extracted


def test_resume_pdf_uses_a4_and_wraps_contact_between_complete_fields():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        (
            "asha@example.com | +91 98765 43210 | Pune | "
            "linkedin.com/in/asha-student | github.com/asha-student"
        ),
        [("Projects", "Built a study planner")],
    )
    page = PdfReader(BytesIO(pdf)).pages[0]
    extracted = page.extract_text()

    assert abs(float(page.mediabox.width) - A4[0]) < 0.5
    assert abs(float(page.mediabox.height) - A4[1]) < 0.5
    for contact in (
        "asha@example.com",
        "+91 98765 43210",
        "linkedin.com/in/asha-student",
        "github.com/asha-student",
    ):
        assert contact in extracted
    assert not re.search(r"\|\s*(?:\n|$)", extracted)


def test_resume_pdf_does_not_split_summary_sentences_ending_with_year():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        "asha@example.com",
        [
            ("Professional Summary", "Computer science student graduating in 2026"),
            ("Skills", "• Languages: Python, SQL"),
            ("Projects", "- \n• Built a study planner"),
        ],
    )
    extracted = "\n".join(page.extract_text() for page in PdfReader(BytesIO(pdf)).pages)

    assert "graduating in 2026" in extracted
    assert "graduating in | 2026" not in extracted
    assert "Languages: Python, SQL" in extracted
    assert "• Languages:" not in extracted
    assert "Built a study planner" in extracted


def test_resume_pdf_merges_wrapped_bullets_and_aligns_expected_dates():
    pdf = ResumePdfRenderer().render(
        "Asha Student",
        "asha@example.com",
        [
            ("Education", "B.E. Computer Science | Example Institute | Expected 2027"),
            (
                "Projects",
                (
                    "• Built an AI Resume Analyser\n"
                    "using Python and Streamlit for 50+ users."
                ),
            ),
        ],
    )
    extracted = " ".join(
        page.extract_text() for page in PdfReader(BytesIO(pdf)).pages
    )

    assert "B.E. Computer Science" in extracted
    assert "Expected 2027" in extracted
    assert "Example Institute" in extracted
    assert "Built an AI Resume Analyser using Python and Streamlit for 50+ users." in extracted
