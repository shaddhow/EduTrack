"""Official academic transcript and trajectory report PDF generator for EduTrack.

Built with ReportLab Platypus for pixel-perfect, multi-page university transcripts.
"""

from __future__ import annotations

import hashlib
import math
from datetime import datetime
from pathlib import Path
from typing import Any

from modules.grading import GRADE_POINTS, calculate_weighted_cgpa

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class NumberedCanvas(canvas.Canvas):
    """Two-pass canvas to compute and render total page count and page decorations."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self) -> None:
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self) -> None:
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages: int) -> None:
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#64748b"))

        # Running header for pages > 1
        if self._pageNumber > 1:
            self.drawString(54, letter[1] - 36, "EduTrack — Official Academic Transcript")
            self.setStrokeColor(colors.HexColor("#e2e8f0"))
            self.setLineWidth(0.75)
            self.line(54, letter[1] - 42, letter[0] - 54, letter[1] - 42)

        # Running footer on every page
        footer_text = f"Page {self._pageNumber} of {total_pages}"
        self.drawRightString(letter[0] - 54, 34, footer_text)
        self.drawString(54, 34, "EduTrack Academic Intelligence — Certified Academic Record")
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.75)
        self.line(54, 46, letter[0] - 54, 46)

        self.restoreState()


class AcademicPDFReport:
    """Generate high-quality, professional university academic transcripts."""

    @staticmethod
    def get_academic_standing(cgpa: float | None) -> tuple[str, str]:
        """Return academic standing label and accent hex color."""
        if cgpa is None:
            return "New Intake / No Graded Records", "#64748b"
        if cgpa >= 3.75:
            return "Dean's Honor Roll", "#059669"
        if cgpa >= 3.50:
            return "High Distinction", "#2563eb"
        if cgpa >= 3.00:
            return "Good Standing", "#0284c7"
        if cgpa >= 2.50:
            return "Satisfactory Pace", "#d97706"
        return "Academic Monitoring", "#dc2626"

    @classmethod
    def generate_transcript_pdf(
        cls,
        filename: str | Path,
        student_info: dict[str, Any],
        enrollments: list[dict[str, Any]],
        current_cgpa: float | None = None,
        completed_credits: float | None = None,
        program_credits: float = 142.0,
    ) -> str:
        """Create a polished multi-page PDF transcript report."""
        output_path = Path(filename).resolve()
        output_path.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54,
        )

        styles = getSampleStyleSheet()

        # Custom Palette
        c_primary = colors.HexColor("#0f172a")     # Deep Slate
        c_secondary = colors.HexColor("#1e3a8a")   # Academic Navy
        c_accent = colors.HexColor("#2563eb")      # Blue Accent
        c_muted = colors.HexColor("#64748b")       # Muted Slate
        c_border = colors.HexColor("#cbd5e1")      # Slate 300
        c_table_hdr = colors.HexColor("#1e293b")   # Slate 800

        # Styles
        style_title = ParagraphStyle(
            "DocTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=c_secondary,
            alignment=1,  # Center
            spaceAfter=3,
        )
        style_dept = ParagraphStyle(
            "DeptTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=c_primary,
            alignment=1,
            spaceAfter=2,
        )
        style_subtitle = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=c_muted,
            alignment=1,
            spaceAfter=14,
        )
        style_meta_label = ParagraphStyle(
            "MetaLabel",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=12,
            textColor=c_muted,
        )
        style_meta_val = ParagraphStyle(
            "MetaVal",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=13,
            textColor=c_primary,
        )
        style_table_hdr = ParagraphStyle(
            "TblHeader",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9,
            leading=11,
            textColor=colors.white,
            alignment=0,
        )
        style_table_cell = ParagraphStyle(
            "TblCell",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=c_primary,
        )
        style_table_cell_center = ParagraphStyle(
            "TblCellCenter",
            parent=style_table_cell,
            alignment=1,
        )
        style_table_cell_bold = ParagraphStyle(
            "TblCellBold",
            parent=style_table_cell,
            fontName="Helvetica-Bold",
            alignment=1,
        )

        elements: list[Any] = []

        # --- UNIVERSITY HEADER ---
        dept_name = str(student_info.get("department") or "CSE").strip()
        intake_val = str(student_info.get("intake") or "-").strip()
        section_val = str(student_info.get("section") or "-").strip()
        elements.append(Paragraph("BANGLADESH UNIVERSITY OF BUSINESS AND TECHNOLOGY (BUBT)", style_title))
        elements.append(Paragraph(f"Department of {dept_name} — Official Grading Standard", style_dept))
        elements.append(Paragraph("EduTrack Smart Academic Trajectory & Student Academic Record (Unofficial Copy)", style_subtitle))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=c_accent, spaceBefore=0, spaceAfter=14))

        # --- STUDENT METADATA & ACADEMIC STANDING CARDS ---
        sid = str(student_info.get("student_id") or "N/A")
        sname = str(student_info.get("name") or f"{dept_name} Student")
        sem = str(student_info.get("semester") or student_info.get("current_semester") or "Current Term")

        calc_cgpa, calc_credits = calculate_weighted_cgpa(enrollments)
        actual_cgpa = calc_cgpa if calc_cgpa is not None else current_cgpa
        comp_credits = completed_credits if completed_credits is not None else calc_credits
        standing_label, standing_color = cls.get_academic_standing(actual_cgpa)
        cgpa_str = f"{actual_cgpa:.2f}" if actual_cgpa is not None else "N/A"
        date_str = datetime.now().strftime("%d %B, %Y")

        meta_data = [
            [
                Paragraph("STUDENT ID", style_meta_label),
                Paragraph(sid, style_meta_val),
                Paragraph("CUMULATIVE GPA", style_meta_label),
                Paragraph(f"<b>{cgpa_str}</b> / 4.00", style_meta_val),
            ],
            [
                Paragraph("STUDENT NAME", style_meta_label),
                Paragraph(sname, style_meta_val),
                Paragraph("COMPLETED CREDITS", style_meta_label),
                Paragraph(f"{comp_credits:g} of {program_credits:g} Cr.", style_meta_val),
            ],
            [
                Paragraph("INTAKE / SECTION", style_meta_label),
                Paragraph(f"Intake {intake_val} · Sec {section_val}", style_meta_val),
                Paragraph("ACADEMIC STANDING", style_meta_label),
                Paragraph(f"<b>{standing_label}</b>", ParagraphStyle("Standing", parent=style_meta_val, textColor=colors.HexColor(standing_color))),
            ],
            [
                Paragraph("SEMESTER / DATE", style_meta_label),
                Paragraph(f"{sem} ({date_str})", style_meta_val),
                Paragraph("DEGREE PROGRAM", style_meta_label),
                Paragraph(f"{dept_name} ({program_credits:g} Credits)", style_meta_val),
            ],
        ]

        meta_table = Table(meta_data, colWidths=[110, 160, 115, 119])
        meta_table.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
                ("BOX", (0, 0), (-1, -1), 1, c_border),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ])
        )
        elements.append(meta_table)
        elements.append(Spacer(1, 16))

        # --- COURSE ENROLLMENT TABLE ---
        table_rows = [
            [
                Paragraph("Sem", style_table_hdr),
                Paragraph("Course Code", style_table_hdr),
                Paragraph("Course Title", style_table_hdr),
                Paragraph("Credits", ParagraphStyle("HdrC", parent=style_table_hdr, alignment=1)),
                Paragraph("Grade", ParagraphStyle("HdrC", parent=style_table_hdr, alignment=1)),
                Paragraph("Grade Point", ParagraphStyle("HdrC", parent=style_table_hdr, alignment=1)),
            ]
        ]

        # Sort enrollments by semester then course code
        def sort_key(row: dict[str, Any]) -> tuple[int, str, str]:
            sno = str(row.get("semester_no", "0")).strip()
            try:
                sem_int = int(sno)
            except ValueError:
                sem_int = 999
            return (sem_int, sno, str(row.get("course_code", "")))

        sorted_enrollments = sorted(enrollments, key=sort_key)

        for i, row in enumerate(sorted_enrollments):
            c_code = str(row.get("course_code", "-"))
            c_title = str(row.get("course_title", "-"))
            c_cred = f"{float(row.get('credit_hours', 0)):g}" if row.get("credit_hours") else "-"
            c_sem = str(row.get("semester_no", "-"))
            c_grade = str(row.get("letter_grade", "-")).strip() or "-"
            if row.get("is_retake"):
                c_grade = f"{c_grade} (R)"
            c_gp = f"{float(row['grade_point']):.2f}" if row.get("grade_point") is not None else "-"

            table_rows.append([
                Paragraph(c_sem, style_table_cell_center),
                Paragraph(c_code, style_table_cell_bold),
                Paragraph(c_title, style_table_cell),
                Paragraph(c_cred, style_table_cell_center),
                Paragraph(c_grade, style_table_cell_bold),
                Paragraph(c_gp, style_table_cell_center),
            ])

        if not sorted_enrollments:
            table_rows.append([
                Paragraph("-", style_table_cell_center),
                Paragraph("No records", style_table_cell),
                Paragraph("No courses currently enrolled or graded.", style_table_cell),
                Paragraph("-", style_table_cell_center),
                Paragraph("-", style_table_cell_center),
                Paragraph("-", style_table_cell_center),
            ])

        col_widths = [38, 76, 230, 48, 52, 60]
        course_table = Table(table_rows, colWidths=col_widths, repeatRows=1)
        
        t_style = [
            ("BACKGROUND", (0, 0), (-1, 0), c_table_hdr),
            ("BOX", (0, 0), (-1, -1), 1, c_border),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]

        # Alternating row colors
        for row_idx in range(1, len(table_rows)):
            bg = colors.HexColor("#f8fafc") if row_idx % 2 == 1 else colors.white
            t_style.append(("BACKGROUND", (0, row_idx), (-1, row_idx), bg))

        course_table.setStyle(TableStyle(t_style))
        elements.append(course_table)
        elements.append(Spacer(1, 20))

        # --- OFFICIAL BUBT GRADING SCALE LEGEND & VERIFICATION HASH ---
        scale_text = " | ".join(f"{k}: {v:.2f}" for k, v in GRADE_POINTS.items()) + " | I: Incomplete | W: Withdrawn | (R): Retake"
        elements.append(
            Paragraph(
                f"<b>BUBT Grading Scale:</b> {scale_text}",
                ParagraphStyle("Scale", parent=styles["Normal"], fontSize=7.5, leading=10, textColor=c_muted),
            )
        )
        elements.append(Spacer(1, 10))

        payload_digest = hashlib.sha256(
            f"{sid}|{cgpa_str}|{comp_credits}|{len(sorted_enrollments)}".encode("utf-8")
        ).hexdigest()[:16].upper()

        sig_data = [
            [
                Paragraph(
                    f"<b>Offline Verification Hash:</b> <code>{payload_digest}</code><br/>"
                    "This document is a locally generated Student Academic Record (Unofficial Copy) from EduTrack.",
                    ParagraphStyle("Note", parent=styles["Normal"], fontSize=8, leading=11, textColor=c_muted),
                ),
                Paragraph(
                    f"<br/><br/>___________________________________<br/><b>Academic Advisor / Dept. Controller</b><br/>Department of {dept_name}, BUBT",
                    ParagraphStyle("Sig", parent=styles["Normal"], fontSize=8.5, leading=12, alignment=2, textColor=c_primary),
                ),
            ]
        ]
        sig_table = Table(sig_data, colWidths=[310, 194])
        sig_table.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ])
        )
        elements.append(KeepTogether([sig_table]))

        # Build document
        doc.build(elements, canvasmaker=NumberedCanvas)
        return str(output_path)

    @classmethod
    def generate_clearance_pdf_for_student(
        cls,
        student_id: str,
        output_path: str | Path | None = None,
    ) -> Path:
        """Generate an offline BUBT 75% Attendance & Merit Waiver Clearance Audit PDF."""
        from modules.crud import AcademicCRUD

        profile = AcademicCRUD.get_student_profile(student_id) or {"student_id": student_id, "name": student_id}
        enrollments = AcademicCRUD.get_student_enrollments(student_id)
        attendance = AcademicCRUD.get_attendance(student_id)
        cgpa, credits = calculate_weighted_cgpa(enrollments)

        target = Path(output_path) if output_path else Path.cwd() / f"BUBT_Clearance_Audit_{student_id}.pdf"
        target.parent.mkdir(parents=True, exist_ok=True)

        doc = SimpleDocTemplate(str(target), pagesize=letter, leftMargin=54, rightMargin=54, topMargin=54, bottomMargin=54)
        styles = getSampleStyleSheet()
        story: list[Any] = [
            Paragraph("<b>BANGLADESH UNIVERSITY OF BUSINESS AND TECHNOLOGY (BUBT)</b>", styles["Title"]),
            Paragraph(f"Exam & Waiver Clearance Audit — Student ID: {student_id}", styles["Heading2"]),
            Paragraph(f"Student: {profile.get('name', student_id)} | Dept: {profile.get('department', 'CSE')} | CGPA: {f'{cgpa:.2f}' if cgpa is not None else 'N/A'} | Credits: {credits:g}", styles["Normal"]),
            Spacer(1, 12),
        ]

        rows = [["Course Code", "Attended", "Total", "Percentage", "Exam Eligibility (75%)"]]
        for rec in attendance:
            tot = int(rec.get("total_classes") or 0)
            att = int(rec.get("attended_classes") or 0)
            pct = (att / tot * 100.0) if tot > 0 else 0.0
            status = "CLEARED" if pct >= 75.0 else "SHORTAGE (<75%)"
            rows.append([str(rec.get("course_code", "-")), str(att), str(tot), f"{pct:.1f}%", status])

        if len(rows) == 1:
            rows.append(["-", "0", "0", "0.0%", "No attendance records"])

        tbl = Table(rows, colWidths=[100, 70, 70, 90, 174])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(tbl)
        doc.build(story, canvasmaker=NumberedCanvas)
        return target
