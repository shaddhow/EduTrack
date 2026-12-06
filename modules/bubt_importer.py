"""Offline BUBT NX portal text and CSV grade/course importer."""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from database.db_config import get_connection
from modules.grading import (
    GRADE_POINTS,
    SPECIAL_NON_GRADED_LETTERS,
    grade_point_for_letter,
    is_non_graded_letter,
)

VALID_LETTERS = set(GRADE_POINTS) | SPECIAL_NON_GRADED_LETTERS
COURSE_CODE_RE = re.compile(r"\b([A-Z]{2,5}\s*-?\s*\d{3,4}[A-Z]?)\b", re.IGNORECASE)
SEMESTER_RE = re.compile(r"\b((?:Spring|Summer|Fall)\s+\d{4}|\d{1,2})\b", re.IGNORECASE)


def parse_bubt_nx_lines(raw_text: str) -> list[dict[str, Any]]:
    """Parse copy-pasted BUBT NX portal rows or CSV lines into normalized records."""
    if not raw_text or not raw_text.strip():
        return []

    records: list[dict[str, Any]] = []
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    for line in lines:
        # Skip common header lines
        lower = line.lower()
        if ("course" in lower and "credit" in lower) or lower.startswith("sl"):
            continue

        # Try CSV/tab-delimited first
        if "\t" in line or line.count(",") >= 2:
            delimiter = "\t" if "\t" in line else ","
            parts = [p.strip() for p in next(csv.reader(io.StringIO(line), delimiter=delimiter))]
            parsed = _parse_parts(parts)
            if parsed:
                records.append(parsed)
                continue

        # Fallback: regex extraction for space-separated BUBT NX copy-paste
        code_match = COURSE_CODE_RE.search(line)
        if not code_match:
            continue
        course_code = re.sub(r"\s+", " ", code_match.group(1).upper()).strip()
        remainder = line[code_match.end():].strip()
        tokens = remainder.split()
        if not tokens:
            continue

        letter_grade: str | None = None
        if tokens and tokens[-1].upper() in VALID_LETTERS:
            letter_grade = tokens.pop().upper()

        semester_no = "Fall 2026"
        sem_match = SEMESTER_RE.search(" ".join(tokens))
        if sem_match:
            semester_no = sem_match.group(1).title()
            rem_text = SEMESTER_RE.sub("", " ".join(tokens), count=1).strip()
            tokens = rem_text.split()

        credit_hours = 3.0
        for idx, tok in enumerate(list(tokens)):
            try:
                val = float(tok)
                if 0.5 <= val <= 6.0:
                    credit_hours = val
                    tokens.pop(idx)
                    break
            except ValueError:
                continue

        title = " ".join(tokens).strip(" -|") or course_code
        records.append({
            "course_code": course_code,
            "course_title": title,
            "credit_hours": credit_hours,
            "semester_no": semester_no,
            "letter_grade": letter_grade,
        })

    return records


def _parse_parts(parts: list[str]) -> dict[str, Any] | None:
    if len(parts) < 2:
        return None
    code_match = COURSE_CODE_RE.search(parts[0]) or COURSE_CODE_RE.search(" ".join(parts))
    if not code_match:
        return None
    course_code = re.sub(r"\s+", " ", code_match.group(1).upper()).strip()
    title = parts[1].strip() if len(parts) > 1 and parts[1].strip() else course_code

    credit_hours = 3.0
    semester_no = "Fall 2026"
    letter_grade: str | None = None

    for part in parts[2:]:
        p = part.strip()
        if not p:
            continue
        if p.upper() in VALID_LETTERS and letter_grade is None:
            letter_grade = p.upper()
            continue
        if SEMESTER_RE.fullmatch(p):
            semester_no = p.title()
            continue
        try:
            val = float(p)
            if 0.5 <= val <= 6.0:
                credit_hours = val
        except ValueError:
            pass

    return {
        "course_code": course_code,
        "course_title": title,
        "credit_hours": credit_hours,
        "semester_no": semester_no,
        "letter_grade": letter_grade,
    }


def import_bubt_nx_records(student_id: str, raw_text: str) -> dict[str, Any]:
    """Parse and upsert BUBT NX course/grade rows into SQLite for a student."""
    parsed = parse_bubt_nx_lines(raw_text)
    if not parsed:
        return {"success": False, "imported": 0, "error": "No valid BUBT course rows found."}

    connection = get_connection()
    imported = 0
    try:
        for item in parsed:
            code = item["course_code"]
            connection.execute(
                """
                INSERT INTO courses (course_code, course_title, credit_hours)
                VALUES (?, ?, ?)
                ON CONFLICT(course_code) DO UPDATE SET
                    course_title = COALESCE(NULLIF(excluded.course_title, ''), courses.course_title),
                    credit_hours = excluded.credit_hours
                """,
                (code, item["course_title"], item["credit_hours"]),
            )
            letter = item["letter_grade"]
            gp = None if is_non_graded_letter(letter) else grade_point_for_letter(letter)
            # Detect if this course already exists in an earlier semester (retake)
            prior = connection.execute(
                """
                SELECT 1 FROM enrollments
                WHERE student_id = ? AND course_code = ? AND semester_no != ?
                LIMIT 1
                """,
                (student_id, code, item["semester_no"]),
            ).fetchone()
            is_retake = 1 if prior is not None else 0

            connection.execute(
                """
                INSERT INTO enrollments (
                    student_id, course_code, semester_no,
                    letter_grade, grade_point, is_retake
                )
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(student_id, course_code, semester_no) DO UPDATE SET
                    letter_grade = excluded.letter_grade,
                    grade_point = excluded.grade_point,
                    is_retake = excluded.is_retake
                """,
                (student_id, code, item["semester_no"], letter, gp, is_retake),
            )
            imported += 1
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    return {"success": True, "imported": imported, "records": parsed}
