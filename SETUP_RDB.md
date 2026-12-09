# CollegeFootballRDBCardamone - Week 15 update

This is an overlay containing the instructor's API files, the four example procedures shown in the recording, and the additional procedures referenced by the class ZIP. It uses your existing table names and existing football data.

## Database setup
1. Copy the API and Data folders into your existing MIST353 project, merging directories. Back up any customized versions of the same files first.
2. Open Data/SchemaUpdates.sql in VS Code and connect to CollegeFootballRDBCardamone. Execute the script.
3. Open Data/Week15ProgrammingObjects.sql and execute it. This is the complete set of 17 procedures used by the API; ProgrammingObjects.sql contains only the earlier classroom examples.
4. Refresh the database's Stored Procedures folder in SQL Server Object Explorer.

Do not execute CreateTables.sql. That file drops the existing tables. SchemaUpdates.sql adds missing columns and weekly-game tables without deleting existing records.

The registration API stores salted password hashes rather than plaintext. Existing users without a password hash cannot authenticate until a password has been set. The stadium city/state fields are nullable, because the original table does not have those fields. New weekly game groups are initially empty.

## API setup
In a VS Code PowerShell terminal opened at the project root:

```powershell
.\.venv\Scripts\Activate.ps1
cd API
pip install -r requirements.txt
Copy-Item .env.example .env
```

If an .env already exists, do not overwrite it. Open .env in VS Code and fill in DB_LOGIN and DB_PASSWORD with your own Azure SQL credentials. Do not commit .env.

```powershell
python test_get_db_connection.py
python -m uvicorn main_api:app --reload
```

Open http://127.0.0.1:8000/docs to view and test the endpoints. This is the classroom API prototype and should be run locally, not exposed to the public: it does not implement authorization for administrative actions.

## Verification

The script installs the stored procedures without running any example inserts, updates or deletes. Use the read-only procedure listing at the end of Week15ProgrammingObjects.sql to confirm installation. On the API docs page, use GET /get_all_teams_by_conference first. Use actual IDs returned by your database when testing write operations.

Weekly games return PredictionStatus as Open for upcoming, unscored games and Closed otherwise. Team schedules and rosters include all years when their optional year parameter is omitted; supplying a year filters the results.

Verified December 3, 2026: the live Azure SQL connection test passed, all 17 procedures were installed, and row counts remained unchanged across all 23 existing tables. Live API function checks passed for teams, schedule defaults and filters, roster defaults and filters, weekly games, and the leaderboard. Weekly games returned no rows, so Open/Closed display values still need verification with configured weekly games. Python syntax, FastAPI loading (17 routes), password hashing, and API-to-procedure coverage checks also passed. Write endpoints were not exercised with sample records.
