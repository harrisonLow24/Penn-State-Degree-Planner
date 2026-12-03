"""Integration tests for the Course Planner's actual Flask/DuckDB endpoints.

Every test starts with a new temporary database populated from db/schema.sql
and db/data.sql. No reads or changes to the application's regular database.
"""
import importlib.util
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def client(tmp_path, monkeypatch):
    database = tmp_path / "planner_test.duckdb"
    with duckdb.connect(str(database)) as connection:
        connection.execute((ROOT / "db" / "schema.sql").read_text(encoding="utf-8"))
        connection.execute((ROOT / "db" / "data.sql").read_text(encoding="utf-8"))

    spec = importlib.util.spec_from_file_location(
        "degree_planner_app", ROOT / "frontend" / "app.py"
    )
    planner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(planner)
    monkeypatch.setattr(planner, "DB_PATH", str(database))
    planner.app.config.update(TESTING=True)

    with planner.app.test_client() as flask_client:
        yield flask_client


def plan_for_second_student(client):
    response = client.get("/api/signin", query_string={"login_id": "imm5385"})
    assert response.status_code == 200
    return response.get_json()["plan_id"]


def add_other_section(client, *, start, end):
    # /api/time_conflicts compares the two planned sections' meetings.
    planner = client.application.view_functions["health"].__globals__
    database = planner["DB_PATH"]
    with duckdb.connect(database) as connection:
        connection.execute(
            """INSERT INTO section
               (section_id, class_num, capacity, campus, meet_type, term_id, course_id)
               VALUES (3003, 'TEST-3003', 40, 'UP', 'IN_PERSON', 8, 2003)"""
        )
        connection.execute(
            """INSERT INTO meeting
               (meeting_id, location, section_id, start_time, end_time, days_of_week)
               VALUES (4003, 'Test Room', 3003, ?, ?, 2)""",
            (start, end),
        )
        connection.execute(
            """INSERT INTO planned_course
               (pc_id, term_id, plan_id, section_id, course_id, manual_courses)
               VALUES (7002, 8, 6001, 3003, NULL, NULL)"""
        )


# Authentication: 3 tests

def test_signin_requires_login_id(client):
    response = client.get("/api/signin")
    assert response.status_code == 400
    assert "login_id" in response.get_json()["error"]


def test_signin_existing_student_returns_existing_plan(client):
    response = client.get("/api/signin", query_string={"login_id": "hml5637"})
    assert response.status_code == 200
    body = response.get_json()
    assert body["student"]["stu_id"] == 1001
    assert body["plan_id"] == 6001


def test_signin_new_student_creates_a_plan(client):
    response = client.get("/api/signin", query_string={"login_id": "new_qa_user"})
    assert response.status_code == 200
    body = response.get_json()
    assert body["student"]["login_id"] == "new_qa_user"
    assert isinstance(body["plan_id"], int)


# Course search: 3 tests

def test_search_returns_seeded_courses(client):
    response = client.get("/api/courses/search")
    assert response.status_code == 200
    assert len(response.get_json()["items"]) == 2


def test_search_matches_course_code_prefix(client):
    response = client.get(
        "/api/courses/search", query_string={"q": "CMPSC 431"}
    )
    assert response.status_code == 200
    items = response.get_json()["items"]
    assert len(items) == 1
    assert items[0]["cata_num"] == "431W"


def test_search_unknown_course_returns_empty_list(client):
    response = client.get(
        "/api/courses/search", query_string={"q": "NO_SUCH_COURSE"}
    )
    assert response.status_code == 200
    assert response.get_json()["items"] == []


# Prerequisites / plan validation: 3 tests

def test_add_course_rejects_missing_fields(client):
    response = client.post("/api/plan/add_course", json={})
    assert response.status_code == 400


def test_add_course_rejects_unmet_prerequisite(client):
    plan_id = plan_for_second_student(client)
    response = client.post(
        "/api/plan/add_course",
        json={"plan_id": plan_id, "term_id": 8, "course_id": 2002},
    )
    assert response.status_code == 400
    assert "prerequisites" in response.get_json()["error"]


def test_add_course_allows_satisfied_prerequisite(client):
    plan_id = plan_for_second_student(client)
    completed = client.post(
        "/api/history/add_course",
        json={"stu_id": 1002, "course_id": 2003, "grade": "A"},
    )
    assert completed.status_code == 200
    response = client.post(
        "/api/plan/add_course",
        json={"plan_id": plan_id, "term_id": 8, "course_id": 2002},
    )
    assert response.status_code == 200
    assert response.get_json()["ok"] is True


# Schedule conflicts: 4 tests

def test_conflicts_requires_plan_id(client):
    response = client.get("/api/time_conflicts")
    assert response.status_code == 400


def test_schedule_with_one_section_has_no_conflicts(client):
    response = client.get("/api/time_conflicts", query_string={"plan_id": 6001})
    assert response.status_code == 200
    assert response.get_json()["items"] == []


def test_overlapping_tuesday_meetings_conflict(client):
    add_other_section(client, start="11:30", end="12:30")
    response = client.get("/api/time_conflicts", query_string={"plan_id": 6001})
    assert response.status_code == 200
    pairs = {
        (item["sec_a"], item["sec_b"]) for item in response.get_json()["items"]
    }
    assert (3002, 3003) in pairs


def test_back_to_back_meetings_do_not_conflict(client):
    add_other_section(client, start="12:05", end="13:00")
    response = client.get("/api/time_conflicts", query_string={"plan_id": 6001})
    assert response.status_code == 200
    assert response.get_json()["items"] == []


# Database and API validation: 2 tests

def test_health_reports_test_database_and_tables(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["ok"] is True
    assert data["db"].endswith("planner_test.duckdb")
    assert "course" in data["tables"]


def test_plan_requires_plan_id(client):
    response = client.get("/api/plan")
    assert response.status_code == 400


def test_recommended_course_can_be_added_after_prerequisite(client):
    # A first-year course in the seeded student's major, requiring Discrete Math.
    database = client.application.view_functions["health"].__globals__["DB_PATH"]
    with duckdb.connect(database) as connection:
        connection.execute("INSERT INTO course (course_id, title, subject, cata_num, credits) VALUES (2004, 'Lab', 'TEST', '101', '3')")
        connection.execute("INSERT INTO course_prereq (cp_id, prereq_course_id, course_id, min_grade) VALUES (2, 2003, 2004, 2)")
        connection.execute("INSERT INTO major_courses (major_course_id, major_id, course_id, eligible_course) VALUES (8003, 1, 2004, TRUE)")

    student = {"stu_id": 1001, "plan_id": 6001}
    def recommendations():
        response = client.get("/api/recommendations", query_string=student)
        assert response.status_code == 200
        return [row["course_id"] for row in response.get_json()["items"]]

    assert 2004 not in recommendations()
    target = {"plan_id": 6001, "term_id": 8, "course_id": 2004}
    assert client.post("/api/plan/add_course", json=target).status_code == 400
    grade = {"stu_id": 1001, "course_id": 2003, "grade": "A"}
    assert client.post("/api/history/add_course", json=grade).status_code == 200
    assert 2004 in recommendations()
    assert client.post("/api/plan/add_course", json=target).status_code == 200
    assert 2004 not in recommendations()
