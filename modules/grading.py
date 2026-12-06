"""BUBT CSE percentage-to-letter-grade and grade-point mapping."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any


GRADE_POINTS: dict[str, float] = {
    "A+": 4.00,
    "A": 3.75,
    "A-": 3.50,
    "B+": 3.25,
    "B": 3.00,
    "B-": 2.75,
    "C+": 2.50,
    "C": 2.25,
    "D": 2.00,
    "F": 0.00,
}

SPECIAL_NON_GRADED_LETTERS: frozenset[str] = frozenset({"I", "W"})

BUBT_DEPARTMENTS: dict[str, float] = {
    "CSE": 142.0,
    "EEE": 148.0,
    "BBA": 126.0,
    "English": 126.0,
    "Law": 136.0,
    "Textile": 160.0,
    "Civil": 160.0,
    "Economics": 126.0,
    "Architecture": 195.0,
}

PERCENTAGE_BANDS = (
    (80.0, "A+"),
    (75.0, "A"),
    (70.0, "A-"),
    (65.0, "B+"),
    (60.0, "B"),
    (55.0, "B-"),
    (50.0, "C+"),
    (45.0, "C"),
    (40.0, "D"),
)


def is_non_graded_letter(letter_grade: str | None) -> bool:
    """Return True if the letter grade is Incomplete (I) or Withdrawn (W)."""
    if letter_grade is None:
        return False
    return letter_grade.strip().upper() in SPECIAL_NON_GRADED_LETTERS


def grade_point_for_letter(letter_grade: str | None) -> float | None:
    """Return the official BUBT grade point for a letter grade, if recognized."""
    if letter_grade is None:
        return None
    return GRADE_POINTS.get(letter_grade.strip().upper())


def grade_point_for_enrollment(enrollment: Mapping[str, Any]) -> float | None:
    """Resolve an enrollment to a valid BUBT point, rejecting legacy non-BUBT values."""
    letter = enrollment.get("letter_grade")
    if is_non_graded_letter(letter):
        return None
    grade_point = grade_point_for_letter(letter)
    if grade_point is not None:
        return grade_point

    try:
        stored_point = float(enrollment["grade_point"])
    except (KeyError, TypeError, ValueError):
        return None
    if not math.isfinite(stored_point) or stored_point not in GRADE_POINTS.values():
        return None
    return stored_point


def grade_from_percentage(percentage: float) -> tuple[str, float]:
    """Convert a percentage in [0, 100] to its BUBT letter grade and points."""
    if isinstance(percentage, bool) or not isinstance(percentage, (int, float)):
        raise TypeError("Percentage must be a number.")
    score = float(percentage)
    if not math.isfinite(score) or not 0 <= score <= 100:
        raise ValueError("Percentage must be between 0 and 100.")

    for threshold, letter_grade in PERCENTAGE_BANDS:
        if score >= threshold:
            return letter_grade, GRADE_POINTS[letter_grade]
    return "F", GRADE_POINTS["F"]


def calculate_weighted_cgpa(
    enrollments: Iterable[Mapping[str, Any]],
    deduplicate_retakes: bool = True,
) -> tuple[float | None, float]:
    """Return CGPA and graded credits using BUBT points for recognized letters.

    When ``deduplicate_retakes`` is True and rows include ``course_code``,
    repeated attempts for the same course keep the highest earned grade point
    (BUBT retake/improvement policy). ``I`` and ``W`` grades are excluded.
    """
    best_by_course: dict[str, tuple[float, float]] = {}
    ungrouped: list[tuple[float, float]] = []

    for enrollment in enrollments:
        try:
            credits = float(enrollment["credit_hours"])
            grade_point = grade_point_for_enrollment(enrollment)
            if (
                not math.isfinite(credits)
                or credits <= 0
                or grade_point is None
            ):
                continue
        except (KeyError, TypeError, ValueError):
            continue

        raw_code = enrollment.get("course_code") if deduplicate_retakes else None
        if isinstance(raw_code, str) and raw_code.strip():
            code = raw_code.strip().upper()
            prev = best_by_course.get(code)
            if prev is None or grade_point > prev[1]:
                best_by_course[code] = (credits, grade_point)
        else:
            ungrouped.append((credits, grade_point))

    items = list(best_by_course.values()) + ungrouped
    total_credits = sum(c for c, _ in items)
    total_grade_points = sum(c * gp for c, gp in items)
    cgpa = total_grade_points / total_credits if total_credits else None
    return cgpa, total_credits


def calculate_required_final_marks(
    mid_marks: float,
    continuous_marks: float,
    target_letter: str = "A+",
    max_final: float = 40.0,
) -> dict[str, Any]:
    """Compute Final exam marks needed (out of 40) under BUBT 30+30+40 split."""
    if not math.isfinite(mid_marks) or not 0 <= mid_marks <= 30:
        raise ValueError("Mid-term marks must be between 0 and 30.")
    if not math.isfinite(continuous_marks) or not 0 <= continuous_marks <= 30:
        raise ValueError("Continuous assessment marks must be between 0 and 30.")

    target_upper = target_letter.strip().upper()
    threshold = next(
        (pct for pct, letter in PERCENTAGE_BANDS if letter == target_upper),
        None,
    )
    if threshold is None:
        raise ValueError(f"Unsupported target letter grade: {target_letter!r}")

    pre_final = float(mid_marks) + float(continuous_marks)
    needed = max(0.0, threshold - pre_final)
    feasible = needed <= max_final
    return {
        "target_letter": target_upper,
        "target_percentage": threshold,
        "pre_final_total": round(pre_final, 2),
        "required_final": round(needed, 2),
        "max_final": max_final,
        "feasible": feasible,
        "guaranteed": needed == 0.0,
    }
