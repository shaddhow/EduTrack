"""Tests for the rule-based academic trainer and Gemini prompt context."""

from modules.ai_advisor import AIAdvisorEngine


def test_local_advice_uses_course_and_attendance_records() -> None:
    advisor = AIAdvisorEngine()
    profile = {
        "student_name": "Amina",
        "current_cgpa": 3.22,
        "graded_credits": 42,
        "target_cgpa": 3.8,
        "courses": [{"course_code": "CSE101"}, {"course_code": "MAT102"}],
        "weak_courses": [{"course_code": "MAT102"}],
        "attendance": [
            {"course_code": "MAT102", "attendance_percentage": 60.0}
        ],
        "schedules": [{"course_code": "CSE101", "day": "Monday"}],
    }

    response = advisor.get_academic_advice(
        "Amina",
        3.22,
        42,
        ["MAT102"],
        "How should I improve my CGPA?",
        academic_profile=profile,
    )

    assert "3.22" in response
    assert "MAT102" in response
    assert "below 75%" in response
    assert "42 graded credits" in response
    assert advisor.cloud_error is not None


def test_prompt_contains_complete_profile_and_trainer_instructions() -> None:
    profile = {
        "current_cgpa": 3.22,
        "courses": [{"course_code": "CSE101", "letter_grade": "A"}],
        "attendance": [{"course_code": "CSE101", "attendance_percentage": 90}],
        "schedules": [{"course_code": "CSE101", "day": "Monday"}],
    }
    prompt = AIAdvisorEngine._build_prompt(
        profile,
        [{"role": "user", "text": "Help me prioritize"}],
    )

    assert "strict but encouraging Academic Mentor" in prompt
    assert '"letter_grade": "A"' in prompt
    assert '"attendance_percentage": 90' in prompt
    assert '"day": "Monday"' in prompt
    assert "Help me prioritize" in prompt
    assert "latest message as the question" in prompt


import unittest


class TestOfflineContextPrompt(unittest.TestCase):
    def test_offline_system_prompt_includes_full_student_records(self) -> None:
        profile = {
            "student_name": "Mahabub",
            "student_id": "20255103311",
            "department": "B.Sc. in CSE",
            "intake": "55",
            "section": "06",
            "current_semester": "Fall 2026",
            "current_cgpa": 3.22,
            "graded_credits": 24,
            "remaining_credits": 118,
            "program_credits": 142,
            "target_cgpa": 3.85,
            "required_gpa_for_target": 3.98,
            "semester_trend": {"S1": 3.25, "S2": 3.08, "S3": 3.38},
            "courses": [
                {"course_code": "MAT101", "course_title": "Calculus", "semester_no": 1, "credits": 3, "letter_grade": "B"},
                {"course_code": "CSE101", "course_title": "Intro to CS", "semester_no": 1, "credits": 3, "letter_grade": "A"},
            ],
            "course_marks": [
                {"course_code": "MAT101", "mid_marks": 18, "continuous_marks": 20, "final_marks": 24},
            ],
            "attendance": [
                {"course_code": "MAT101", "attended_classes": 10, "total_classes": 15},
            ],
            "schedules": [
                {"day_of_week": "Monday", "time_slot": "11:00-12:30", "course_code": "MAT101", "room_no": "Room 402"},
            ],
        }
        sys_prompt = AIAdvisorEngine._build_offline_system_prompt(
            profile,
            [{"role": "user", "text": "amar cgpa koto?"}],
        )
        self.assertIn("MAT101", sys_prompt)
        self.assertIn("Mid=18/30", sys_prompt)
        self.assertIn("66.7%, Shortage (<75%)", sys_prompt)
        self.assertIn("Monday 11:00-12:30: MAT101", sys_prompt)
        self.assertIn("S1: 3.25", sys_prompt)
        self.assertIn("Retake keeps highest grade", sys_prompt)
        self.assertIn("amar cgpa koto?", sys_prompt)
        # MAT101 (B=3.00) must appear before CSE101 (A=3.75)
        self.assertLess(sys_prompt.index("MAT101 (Calculus)"), sys_prompt.index("CSE101 (Intro to CS)"))
