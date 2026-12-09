"""
Load Position, Roster, Player, PlayerPosition and PlayerStats for 2025 and 2026
from the CollegeFootballData.com API.

Loads every named player returned by the roster endpoint for each team and season.
Players with unknown positions are still linked to their roster.

Run load_teams.py first (players are attached to teams already in Team).
Keep this file in the same folder as load_teams.py and load_games.py.
"""
import json
import re
from datetime import date, datetime

import pyodbc

from load_games import REFRESH_YEARS, YEARS, cached_get, pick
from load_teams import CONFERENCES, CONN_STR

POSITIONS = ["QB", "RB", "WR", "TE", "OL", "DL", "LB", "CB", "S", "K", "P", "R"]

# API position codes -> your position codes
POSITION_MAP = {
    "QB": "QB",
    "RB": "RB", "FB": "RB", "TB": "RB",
    "WR": "WR",
    "TE": "TE",
    "OL": "OL", "OT": "OL", "OG": "OL", "C": "OL", "G": "OL", "T": "OL",
    "DL": "DL", "DE": "DL", "DT": "DL", "NT": "DL", "EDGE": "DL",
    "LB": "LB", "ILB": "LB", "OLB": "LB", "MLB": "LB",
    "CB": "CB", "DB": "CB",
    "S": "S", "FS": "S", "SS": "S",
    "K": "K", "PK": "K",
    "P": "P", "R": "R", "KR": "R", "PR": "R",
}


def upsert_roster(cur, team_id, year, wins, losses, ties):
    cur.execute("SELECT RosterID FROM Roster WHERE TeamID = ? AND RosterYear = ?", team_id, year)
    row = cur.fetchone()
    if row:
        cur.execute(
            "UPDATE Roster SET SeasonWins = ?, SeasonLosses = ?, SeasonTies = ? WHERE RosterID = ?",
            wins, losses, ties, row[0],
        )
        return row[0]
    cur.execute(
        "INSERT INTO Roster (RosterYear, SeasonWins, SeasonLosses, SeasonTies, TeamID) "
        "OUTPUT INSERTED.RosterID VALUES (?, ?, ?, ?, ?)",
        year, wins, losses, ties, team_id,
    )
    return cur.fetchone()[0]


def coerce_player_dob(player):
    """Return a parsed birth date, or None for an unknown or invalid date."""
    dob_value = pick(player, "birthDate", "birth_date", "dateOfBirth", "dob", "birthdate")
    if dob_value in (None, "", "N/A", "Unknown"):
        return None

    if hasattr(dob_value, "year") and hasattr(dob_value, "month"):
        if hasattr(dob_value, "date"):
            return dob_value.date()
        return dob_value

    if isinstance(dob_value, str):
        value = dob_value.strip()
        if not value:
            return None

        for fmt in (
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%m/%d/%Y",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%S.%f%z",
        ):
            try:
                return datetime.strptime(value, fmt).date()
            except ValueError:
                pass

        iso_value = value.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(iso_value).date()
        except ValueError:
            pass

    try:
        return date.fromisoformat(str(dob_value))
    except ValueError:
        return None


def main():
    conn = pyodbc.connect(CONN_STR, timeout=30)
    cur = conn.cursor()

    # Preserve existing tables and rows while allowing unknown birthdays.
    cur.execute("""
        IF EXISTS (
            SELECT 1 FROM sys.columns
            WHERE object_id = OBJECT_ID('Player') AND name = 'PlayerDOB' AND is_nullable = 0
        )
        BEGIN
            ALTER TABLE Player DROP CONSTRAINT UQ_PlayerName;
            ALTER TABLE Player ALTER COLUMN PlayerDOB DATE NULL;
            ALTER TABLE Player ADD CONSTRAINT UQ_PlayerName UNIQUE (PlayerName, PlayerDOB);
        END
    """)
    cur.execute("UPDATE Player SET PlayerDOB = NULL WHERE PlayerDOB = ?", date(2000, 1, 1))
    # Birthdays are often unavailable; use the API's stable ID to distinguish namesakes.
    cur.execute("""
        IF COL_LENGTH('Player', 'CFBDPlayerId') IS NULL
            ALTER TABLE Player ADD CFBDPlayerId VARCHAR(50) NULL;
        IF EXISTS (SELECT 1 FROM sys.key_constraints
                   WHERE parent_object_id = OBJECT_ID('Player') AND name = 'UQ_PlayerName')
            ALTER TABLE Player DROP CONSTRAINT UQ_PlayerName;
    """)
    cur.execute("""
        IF NOT EXISTS (SELECT 1 FROM sys.indexes
                       WHERE object_id = OBJECT_ID('Player') AND name = 'UQ_PlayerCFBDId')
            CREATE UNIQUE INDEX UQ_PlayerCFBDId ON Player(CFBDPlayerId)
            WHERE CFBDPlayerId IS NOT NULL;
    """)
    conn.commit()

    cur.execute("SELECT TeamID, UniversityName FROM Team")
    teams = {str(name).strip(): team_id for team_id, name in cur.fetchall()}
    print(f"{len(teams)} teams in database")

    # 1. Position
    for pos in POSITIONS:
        cur.execute(
            "IF NOT EXISTS (SELECT 1 FROM Position WHERE PositionName = ?) "
            "INSERT INTO Position (PositionName) VALUES (?)",
            pos, pos,
        )
    conn.commit()
    cur.execute("SELECT PositionName, PositionID FROM Position")
    positions = {str(name).strip(): pid for name, pid in cur.fetchall()}

    # 2. Roster (team season + record)
    rosters = {}
    for year in YEARS:
        for conf in CONFERENCES:
            records = cached_get(
                "/records",
                {"year": year, "conference": conf},
                f"records_{year}_{conf}.json",
                refresh=year in REFRESH_YEARS,
            )
            for r in records:
                team_id = teams.get(pick(r, "team"))
                if not team_id:
                    continue
                total = pick(r, "total") or {}
                rosters[(team_id, year)] = upsert_roster(
                    cur, team_id, year,
                    total.get("wins") or 0, total.get("losses") or 0, total.get("ties") or 0,
                )
        conn.commit()
        print(f"{year}: records loaded")

    # 3. Load every player, regardless of position or availability of statistics.
    added = 0
    for year in YEARS:
        for school, team_id in teams.items():
            roster_id = rosters.get((team_id, year))
            if roster_id is None:
                roster_id = upsert_roster(cur, team_id, year, 0, 0, 0)
                rosters[(team_id, year)] = roster_id

            safe_name = re.sub(r"[^A-Za-z0-9]+", "_", school)
            people = cached_get(
                "/roster", {"team": school, "year": year}, f"roster_{year}_{safe_name}.json"
            )

            batch = []
            for p in people:
                pos = POSITION_MAP.get((pick(p, "position") or "").strip().upper())
                first = (pick(p, "firstName", "first_name") or "").strip()
                last = (pick(p, "lastName", "last_name") or "").strip()
                name = f"{first} {last}".strip()[:50]
                if not name:
                    continue

                dob = coerce_player_dob(p)
                batch.append({
                    "source_id": str(p["id"]),
                    "name": name,
                    "dob": dob.isoformat() if dob else None,
                    "position_id": positions.get(pos),
                })

            # Send a whole roster in one round trip. Existing memberships are preserved.
            cur.execute("""
                SET NOCOUNT ON;
                DECLARE @RosterId INT = ?;
                DECLARE @Players TABLE (SourceId VARCHAR(50), PlayerName VARCHAR(50), PlayerDOB DATE, PositionId INT);
                INSERT INTO @Players
                SELECT SourceId, PlayerName, PlayerDOB, PositionId
                FROM OPENJSON(CAST(? AS NVARCHAR(MAX))) WITH (
                    SourceId VARCHAR(50) '$.source_id',
                    PlayerName VARCHAR(50) '$.name',
                    PlayerDOB DATE '$.dob',
                    PositionId INT '$.position_id'
                );

                -- Assign an API ID to an existing imported player before adding new rows.
                -- When names repeat, assign one ID and create separate rows for the others.
                ;WITH Candidates AS (
                    SELECT P.PlayerId, S.SourceId,
                           ROW_NUMBER() OVER (PARTITION BY P.PlayerId ORDER BY S.SourceId) AS Choice
                    FROM Player P
                    INNER JOIN @Players S ON P.PlayerName = S.PlayerName
                        AND (P.PlayerDOB = S.PlayerDOB OR (P.PlayerDOB IS NULL AND S.PlayerDOB IS NULL))
                    WHERE P.CFBDPlayerId IS NULL AND NOT EXISTS (
                        SELECT 1 FROM Player Existing WHERE Existing.CFBDPlayerId = S.SourceId
                    )
                )
                UPDATE P SET CFBDPlayerId = C.SourceId
                FROM Player P INNER JOIN Candidates C ON P.PlayerId = C.PlayerId
                WHERE C.Choice = 1;

                INSERT INTO Player (CFBDPlayerId, PlayerName, PlayerDOB)
                SELECT DISTINCT S.SourceId, S.PlayerName, S.PlayerDOB
                FROM @Players S
                WHERE NOT EXISTS (
                    SELECT 1 FROM Player P
                    WHERE P.CFBDPlayerId = S.SourceId
                );

                INSERT INTO PlayerPosition (PlayerId, PositionId)
                SELECT DISTINCT P.PlayerId, S.PositionId
                FROM @Players S
                INNER JOIN Player P ON P.CFBDPlayerId = S.SourceId
                WHERE S.PositionId IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM PlayerPosition PP
                    WHERE PP.PlayerId = P.PlayerId AND PP.PositionId = S.PositionId
                );

                INSERT INTO PlayerStats (PlayerId, RosterId)
                SELECT DISTINCT P.PlayerId, @RosterId
                FROM @Players S
                INNER JOIN Player P ON P.CFBDPlayerId = S.SourceId
                WHERE NOT EXISTS (
                    SELECT 1 FROM PlayerStats PS
                    WHERE PS.PlayerId = P.PlayerId AND PS.RosterId = @RosterId
                );
                SELECT @@ROWCOUNT AS AddedMemberships;
            """, roster_id, json.dumps(batch))
            roster_added = cur.fetchone()[0]
            added += roster_added
            conn.commit()
            print(f"{year} {school}: {len(people)} source players, {roster_added} new roster memberships")

    cur.close()
    conn.close()
    print(f"Done. {added} player-season rows added.")


if __name__ == "__main__":
    main()
