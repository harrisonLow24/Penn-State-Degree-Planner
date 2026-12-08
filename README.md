# Penn State Course Planner

A local web app for planning a semester of Penn State computer science courses. The planner uses a student's course history to suggest classes that count toward their major, then shows when and where the available sections meet.

![Course planner showing recommendations, planned courses, and a credit summary](DegreePlanner.png)

## Planning a semester

- **Course history.** Record completed courses, edit grades, or remove an entry. The planner uses this history to calculate cumulative GPA, earned credits, and estimated class standing.
- **Course selection.** Search by course code or title, filter by subject or level, or start with the recommendations for your major. When you add a course, the planner checks its prerequisites and whether you've already completed or planned an equivalent course.
- **Final schedule.** Choose sections for the courses in your plan. The **Schedule** tab lists meeting days, times, and locations together and lets you remove a section.

## Local setup

The app uses Flask, DuckDB, and plain JavaScript. The [course catalog and sample sections](db/catalog/) are included as CSV files.

### 1. Install the dependencies

```sh
git clone https://github.com/harrisonLow24/Penn-State-Degree-Planner.git
cd Penn-State-Degree-Planner
python -m pip install -r requirements.txt
```

### 2. Create the database

Run these commands once from the repository root. The first creates the tables and loads the sample records. The second imports the course catalog and section times.

```sh
python -c "from pathlib import Path; import duckdb; db = duckdb.connect('db/course_planner.duckdb'); db.execute(Path('db/schema.sql').read_text(encoding='utf-8')); db.execute(Path('db/data.sql').read_text(encoding='utf-8')); db.close()"
python db/import_catalog.py
```

### 3. Start the app

```sh
python frontend/app.py
```

Open [the planner](http://127.0.0.1:5000) and enter a local student ID such as `demo1234`. To build a first plan, select **Computer Science B.S.**, open **Plan**, and search for **CMPSC 131**. Add the course, then select **View available schedules** to see its sections.

## Tests

```sh
python -m pip install -r requirements-dev.txt
python -m pytest
```

The 16 integration tests run against the Flask API using a fresh DuckDB database for each test. They cover sign-in and plan creation, catalog search, prerequisite checks, course recommendations, and database health. Schedule tests check that overlapping meetings count as conflicts and back-to-back meetings do not.

## Authors

Harrison Low and Ian Mertz built this project for CMPSC 431W (Database Management Systems) at Penn State.
