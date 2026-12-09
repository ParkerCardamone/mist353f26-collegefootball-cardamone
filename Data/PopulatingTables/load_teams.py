"""
Load Conference, Stadium, and Team tables from the CollegeFootballData.com API.

Setup:
    pip install requests pyodbc
    CFBD_API_KEY
    CONN_STR
"""
import json
import os

import pyodbc
import requests

CONN_STR = (
    "Driver={ODBC Driver 18 for SQL Server};"
    "Server=mist353f26-cardamone-server.database.windows.net;"
    "Database=CollegeFootballRDBCardamone;"
    "Uid=parkercardamone;"
    "Pwd=Hawkpride43!;"
    "Encrypt=yes;TrustServerCertificate=no;Connection Timeout=30;"
)

API_KEY = "uXBVTJ1XTXTmvgGbSP0+hUjFGhWcj+DHWnc0D/HeuLaSss9hQdrW5ezO7EgW1mns"

BASE_URL = "https://api.collegefootballdata.com"
HEADERS = {"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"}

# The API filters by conference ABBREVIATION
CONFERENCES = ["SEC", "B1G", "B12", "ACC"]
YEAR = 2026  # season whose conference membership you want

SAVE_RAW_JSON = True  # keep a local copy so re-runs don't spend API calls


def fetch_teams(conference):
    cache_file = f"teams_{conference}_{YEAR}.json"
    if os.path.exists(cache_file):
        with open(cache_file) as f:
            return json.load(f)

    resp = requests.get(
        f"{BASE_URL}/teams",
        headers=HEADERS,
        params={"conference": conference, "year": YEAR},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()

    if SAVE_RAW_JSON:
        with open(cache_file, "w") as f:
            json.dump(data, f, indent=2)
    return data


def get_or_create_conference(cur, name):
    cur.execute("SELECT ConferenceId FROM Conference WHERE ConferenceName = ?", name)
    row = cur.fetchone()
    if row:
        return row[0]
    cur.execute(
        "INSERT INTO Conference (ConferenceName) OUTPUT INSERTED.ConferenceId VALUES (?)",
        name,
    )
    return cur.fetchone()[0]


def get_or_create_stadium(cur, loc, team_id):
    name = (loc.get("name") or "Unknown Stadium")[:50]
    city = (loc.get("city") or "Unknown")[:50]
    state = (loc.get("state") or "NA")[:2]
    address = f"{city}, {state}" if city and state else (city[:50] if city else state[:50])
    address = address[:50]
    capacity = int(loc.get("capacity") or 0)
    field = "Grass" if loc.get("grass") else "Artificial Turf"

    cur.execute(
        "SELECT StadiumId FROM Stadium WHERE StadiumName = ? AND StadiumAddress = ? AND TeamId = ?",
        name,
        address,
        team_id,
    )
    row = cur.fetchone()
    if row:
        return row[0]

    cur.execute(
        "INSERT INTO Stadium (StadiumName, StadiumAddress, StadiumCapacity, StadiumGrassType, TeamId) "
        "OUTPUT INSERTED.StadiumId VALUES (?, ?, ?, ?, ?)",
        name,
        address,
        capacity,
        field,
        team_id,
    )
    return cur.fetchone()[0]


def insert_team(cur, university, team_name, conference_id):
    cur.execute("SELECT TeamId FROM Team WHERE UniversityName = ?", university)
    row = cur.fetchone()
    if row:
        return row[0], False  # already loaded

    cur.execute(
        "INSERT INTO Team (TeamName, ConferenceId, UniversityName) OUTPUT INSERTED.TeamId VALUES (?, ?, ?)",
        team_name,
        conference_id,
        university,
    )
    return cur.fetchone()[0], True


def main():
    conn = pyodbc.connect(CONN_STR)
    cur = conn.cursor()

    for conf in CONFERENCES:
        teams = fetch_teams(conf)
        print(f"{conf}: {len(teams)} teams returned")

        for t in teams:
            conf_name = (t.get("conference") or conf or "Unknown")[:50]
            conference_id = get_or_create_conference(cur, conf_name)

            university = (t.get("school") or "Unknown")[:50]
            team_name = (t.get("mascot") or t.get("school") or "Unknown")[:50]
            team_id, added = insert_team(cur, university, team_name, conference_id)

            stadium_id = get_or_create_stadium(cur, t.get("location") or {}, team_id)
            print(f"   {'added' if added else 'skipped'}: {university} ({team_name})")

        conn.commit()

    cur.close()
    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
