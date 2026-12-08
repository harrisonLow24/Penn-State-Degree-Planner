# Penn State Course Planner

A web app for planning Penn State computer science courses. You can enter the courses you've already taken, see what you can take next, and pick class sections from the sample schedule.

![Course planner showing recommendations, planned courses, and a credit summary](DegreePlanner.png)

## What you can do

- Search the course catalog by course code or title and filter by subject or course level.
- Record completed courses and grades to see your GPA and earned credits.
- Get course suggestions based on your major and the prerequisites you've completed. The planner also checks prerequisites and equivalent courses before adding a course.
- Add courses to a term and browse sections with meeting times and locations.

## Run it locally

From a fresh clone, run:

```sh
git clone https://github.com/harrisonLow24/Penn-State-Degree-Planner.git
cd Penn-State-Degree-Planner
python -m pip install -r requirements.txt
python -c "from pathlib import Path; import duckdb; db = duckdb.connect('db/course_planner.duckdb'); db.execute(Path('db/schema.sql').read_text(encoding='utf-8')); db.execute(Path('db/data.sql').read_text(encoding='utf-8')); db.close()"
python db/import_catalog.py
python frontend/app.py
```

The database setup and catalog import are one-time steps. To start the app again, run `python frontend/app.py`.

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) and enter a made-up ID such as `demo1234`. Select **Computer Science B.S.**, then open **Plan** and search for **CMPSC 131**. Add it to the plan and click **View available schedules** to see its sections.

The app uses the CSV files in [`db/catalog/`](db/catalog/) for its course catalog and sample sections. It runs locally with Flask, DuckDB, and plain JavaScript.

## Tests

```sh
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests use temporary DuckDB databases and cover course search, prerequisite checks, and changes to plans and course history.

Built by Harrison Low and Ian Mertz for CMPSC 431W at Penn State.
