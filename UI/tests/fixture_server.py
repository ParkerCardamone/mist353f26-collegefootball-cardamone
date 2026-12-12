"""Isolated UI test server. Uses in-memory fixtures; never connects to SQL.

From the project root: .venv/Scripts/python.exe UI/tests/fixture_server.py
Open http://127.0.0.1:8001/. All data resets when the process stops.
"""
import sys
from pathlib import Path
from datetime import date, timedelta

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'API'))
import main_api
from fastapi import HTTPException

TEAMS = [
    dict(TeamID=1, UniversityName='West Virginia', TeamName='Mountaineers', ConferenceName='Big 12'),
    dict(TeamID=2, UniversityName='Penn State', TeamName='Nittany Lions', ConferenceName='Big Ten'),
    dict(TeamID=3, UniversityName='Alabama', TeamName='Crimson Tide', ConferenceName='SEC'),
]
favorites = set()
pick = {}
user = dict(AppUserID=99, FirstName='Test', LastName='Fan', AppUserEmail='fan@example.invalid', AppUserRole='User')

def teams(conference=None):
    return [t for t in TEAMS if not conference or t['ConferenceName'] == conference]

def auth(email, password):
    if email != user['AppUserEmail'] or password != 'fixture-password':
        raise HTTPException(401, 'Invalid email or password')
    return user.copy()

def register(first, last, email, password):
    user.update(FirstName=first, LastName=last, AppUserEmail=email)
    return {'AppUserID': 99}

def add_favorite(user_id, team_id):
    favorites.add(team_id)
    return {'TeamID':team_id}

def remove_favorite(user_id, team_id):
    favorites.discard(team_id)
    return {'TeamID':team_id}

def schedule(team_id, season_year=None, home_away=None):
    rows = [dict(GameID=10+y, GameDate=f'{y}-09-15', GameTime=43200,
                 HomeAway='Home' if y == 2026 else 'Away', OpponentUniversity='Penn State',
                 OpponentTeam='Nittany Lions', StadiumName='Test Stadium', StadiumCity=None,
                 StadiumState=None, TeamScore=24, OpponentScore=17, Result='Win') for y in (2025,2026)]
    return [r for r in rows if (season_year is None or int(r['GameDate'][:4]) == season_year)
            and (home_away is None or r['HomeAway'] == home_away)]

def roster(team_id, roster_year=None):
    return [dict(UniversityName='West Virginia', TeamName='Mountaineers', RosterYear=y,
                 PlayerID=y, PlayerName='Test Player', Positions='Quarterback')
            for y in (2025,2026) if roster_year is None or y == roster_year]

def games(week_start_date=None, app_user_id=None):
    if week_start_date == '2000-01-01':
        return []
    common = dict(WeekStartDate=str(date.today()), GameDate=str(date.today()+timedelta(days=7)),
                  GameTime='15:30:00', HomeTeamID=1, HomeUniversity='West Virginia', HomeTeam='Mountaineers',
                  AwayTeamID=2, AwayUniversity='Penn State', AwayTeam='Nittany Lions', StadiumName='Test Stadium',
                  StadiumCity=None, StadiumState=None, HomeScore=None, AwayScore=None, WinnerTeamID=None,
                  PredictedWinnerTeamID=None, PredictedMargin=None, PredictionDateTime=None)
    return [dict(common, GameID=100, PredictionStatus='Open', **(pick if app_user_id else {})),
            dict(common, GameID=101, PredictionStatus='Closed')]

def prediction(user_id, game_id, winner, margin):
    if game_id != 100:
        raise HTTPException(400, 'Picks are closed for this game.')
    pick.update(PredictedWinnerTeamID=winner, PredictedMargin=margin)
    return {'GamePredictionID':1}

main_api.get_all_teams_by_conference = teams
main_api.authenticate_user = auth
main_api.register_user = register
main_api.get_favorite_teams = lambda user_id: [t for t in TEAMS if t['TeamID'] in favorites]
main_api.add_favorite_team = add_favorite
main_api.remove_favorite_team = remove_favorite
main_api.get_team_schedule = schedule
main_api.get_team_roster = roster
main_api.get_weekly_games_of_interest = games
main_api.make_prediction = prediction
main_api.get_weekly_leaderboard = lambda week_start_date=None: [dict(LeaderboardRank=1,
    AppUserID=99, FirstName='Test', LastName='Fan', NumberOfCorrectPredictions=3,
    TotalDifferenceFromPredictedMargins=8)]

if __name__ == '__main__':
    import uvicorn
    print('ISOLATED UI FIXTURES: no SQL connection; port 8001')
    uvicorn.run(main_api.app, host='127.0.0.1', port=8001)
