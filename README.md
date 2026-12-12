This database is meant to predict college football games. The system will use various data points to predict who will win each game of each week. 
There is no way to perfectly predict who will win. This system hopes to predict more accurately than not.

## Fieldhouse web interface

Fieldhouse is the green-themed, mobile-friendly interface for this project.
It includes team search and conference filters, schedules and results, rosters,
accounts, favorites, weekly predictions, and the leaderboard. It uses the existing
Azure SQL data and stored procedures. No frontend installation or build is needed.

For an easy start, double-click **Start Fieldhouse.cmd** in the project folder.
Keep its terminal window open, then visit **http://127.0.0.1:8000/**. Run the
launcher again after restarting your computer or closing the server. The website
is served by a local process and is available only while that process is running.

Alternatively, use PowerShell from the project root:

```powershell
.\.venv\Scripts\Activate.ps1
cd API
python -m uvicorn main_api:app --reload
```

Open **http://127.0.0.1:8000/** for the interface. API documentation is still at
**http://127.0.0.1:8000/docs**. If a server is already running without `--reload`,
stop it with Ctrl+C and run the command above to load the new UI route.

Browse teams without an account. Use **Sign in → Create an account** to save
favorites and picks. Account information is remembered for the current browser
tab; passwords are never saved in browser storage. On team cards, select
**Schedule & roster** to view games or players. Leaving the year blank includes
all available years. Weekly picks require games assigned to a weekly group and
remain open only until kickoff. An empty weekly page means there are no assigned
games for the selected week; team schedules are still available.

Keep this classroom application on localhost: the existing API identifies users
by ID and does not implement server-side sessions or authorization. See
[SETUP_RDB.md](SETUP_RDB.md) for database configuration.

### Isolated UI testing

Run the four automated route and error-handling checks without connecting to SQL:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s UI -v
```

`UI/tests/fixture_server.py` runs the same app with in-memory test responses on
port 8001. It never connects to SQL and resets on shutdown:

```powershell
.\.venv\Scripts\python.exe UI\tests\fixture_server.py
```

Open **http://127.0.0.1:8001/** only for testing. The fixture login is
`fan@example.invalid` / `fixture-password`; registration, favorites, and picks
modify temporary test data only. The date `2000-01-01` produces an empty week.
The normal application on port 8000 always uses the real database.
