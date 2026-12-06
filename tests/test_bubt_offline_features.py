"""Unit tests for BUBT offline professional features."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from modules.bubt_importer import parse_bubt_nx_lines
from modules.grading import (
    BUBT_DEPARTMENTS,
    calculate_required_final_marks,
    calculate_weighted_cgpa,
    grade_point_for_enrollment,
)
from modules.pdf_generator import AcademicPDFReport


class TestBUBTOfflineFeatures(unittest.TestCase):
    def test_special_grades_i_and_w_excluded_from_cgpa(self) -> None:
        enrollments = [
            {"course_code": "CSE 101", "credit_hours": 3.0, "letter_grade": "A+"},
            {"course_code": "CSE 103", "credit_hours": 3.0, "letter_grade": "I", "grade_point": 3.5},
            {"course_code": "CSE 105", "credit_hours": 3.0, "letter_grade": "W"},
        ]
        self.assertIsNone(grade_point_for_enrollment(enrollments[1]))
        self.assertIsNone(grade_point_for_enrollment(enrollments[2]))
        cgpa, credits = calculate_weighted_cgpa(enrollments)
        self.assertAlmostEqual(cgpa or 0.0, 4.00, places=2)
        self.assertAlmostEqual(credits, 3.0, places=2)

    def test_retake_deduplication_keeps_highest_grade(self) -> None:
        enrollments = [
            {"course_code": "CSE 201", "credit_hours": 3.0, "letter_grade": "F"},
            {"course_code": "CSE 201", "credit_hours": 3.0, "letter_grade": "A-"},
            {"course_code": "CSE 203", "credit_hours": 3.0, "letter_grade": "B+"},
        ]
        cgpa, credits = calculate_weighted_cgpa(enrollments)
        # (3.50 + 3.25) / 2 = 3.375
        self.assertAlmostEqual(cgpa or 0.0, 3.375, places=3)
        self.assertAlmostEqual(credits, 6.0, places=2)

    def test_required_final_marks_projection(self) -> None:
        res = calculate_required_final_marks(mid_marks=24.0, continuous_marks=25.0, target_letter="A+")
        self.assertEqual(res["pre_final_total"], 49.0)
        self.assertEqual(res["required_final"], 31.0)
        self.assertTrue(res["feasible"])

    def test_bubt_nx_offline_parser(self) -> None:
        sample = (
            "CSE 101\tStructured Programming\t3.0\tFall 2025\tA+\n"
            "CSE 103,Discrete Mathematics,3.0,Spring 2026,A-\n"
        )
        parsed = parse_bubt_nx_lines(sample)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["course_code"], "CSE 101")
        self.assertEqual(parsed[0]["letter_grade"], "A+")
        self.assertEqual(parsed[1]["course_code"], "CSE 103")
        self.assertEqual(parsed[1]["letter_grade"], "A-")

    def test_departments_and_pdf_generation(self) -> None:
        self.assertIn("CSE", BUBT_DEPARTMENTS)
        self.assertEqual(BUBT_DEPARTMENTS["EEE"], 148.0)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "transcript.pdf"
            path_str = AcademicPDFReport.generate_transcript_pdf(
                out,
                {"student_id": "20255103311", "name": "Test Student", "department": "CSE", "intake": "52", "section": "06"},
                [
                    {"semester_no": "1", "course_code": "CSE 101", "course_title": "Programming", "credit_hours": 3.0, "letter_grade": "A+", "grade_point": 4.0, "is_retake": 0},
                    {"semester_no": "2", "course_code": "CSE 103", "course_title": "Discrete Math", "credit_hours": 3.0, "letter_grade": "A", "grade_point": 3.75, "is_retake": 1},
                ],
                program_credits=142.0,
            )
            self.assertTrue(Path(path_str).exists())
            self.assertGreater(Path(path_str).stat().st_size, 1000)


if __name__ == "__main__":
    unittest.main()
