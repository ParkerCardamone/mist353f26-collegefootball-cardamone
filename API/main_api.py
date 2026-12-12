from fastapi import FastAPI, Body
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import pymssql
from get_all_teams_by_conference import get_all_teams_by_conference
from register_user import register_user
from authenticate_user import authenticate_user
from add_favorite_team import add_favorite_team
from remove_favorite_team import remove_favorite_team
from get_favorite_teams import get_favorite_teams
from schedule_game import schedule_game
from update_game_scores import update_game_scores
from create_weekly_games_of_interest import create_weekly_games_of_interest
from assign_game_to_week import assign_game_to_week
from get_weekly_games_of_interest import get_weekly_games_of_interest
from make_prediction import make_prediction
from get_game_results import get_game_results
from get_weekly_leaderboard import get_weekly_leaderboard
from get_team_roster import get_team_roster
from get_team_schedule import get_team_schedule


app = FastAPI()
ui_directory = Path(__file__).resolve().parent.parent / "UI"
app.mount("/ui", StaticFiles(directory=ui_directory), name="ui")

@app.exception_handler(pymssql.Error)
async def database_error(request, error):
    # Keep database internals out of browser messages, while explaining actions
    # a fan can take when a write conflicts with existing or recently changed data.
    code = error.args[0] if error.args else None
    if code in (2601, 2627):
        message = ("An account with that email already exists. Please sign in."
                   if request.url.path == "/register_user"
                   else "That item already exists. Refresh the page and try again.")
        return JSONResponse(status_code=409, content={"detail": message})
    if code == 50001:
        return JSONResponse(status_code=422, content={"detail": "Enter a winning margin of zero or more points."})
    if code == 50002:
        return JSONResponse(status_code=409, content={"detail": "Picks have closed or this matchup has changed. Refresh the games and try again."})
    return JSONResponse(status_code=503, content={"detail": "The football database is temporarily unavailable. Please try again in a moment."})

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ui_directory / "index.html")

@app.get("/get_all_teams_by_conference")
def get_teams_by_conference(conference:str = None):
    return get_all_teams_by_conference(conference)

@app.post("/register_user")
def register_new_user(first_name:str = Body(...), last_name:str = Body(...), app_user_email:str = Body(...), app_user_password:str = Body(...)):
    return register_user(first_name, last_name, app_user_email, app_user_password)

@app.post("/authenticate_user")
def login_user(app_user_email:str = Body(...), app_user_password:str = Body(...)):
    return authenticate_user(app_user_email, app_user_password)

@app.post("/add_favorite_team")
def add_team_to_favorites(app_user_id:int, team_id:int):
    return add_favorite_team(app_user_id, team_id)

@app.post("/remove_favorite_team")
def remove_team_from_favorites(app_user_id:int, team_id:int):
    return remove_favorite_team(app_user_id, team_id)

@app.get("/get_favorite_teams")
def get_favorites_for_user(app_user_id:int):
    return get_favorite_teams(app_user_id)

@app.post("/schedule_game")
def schedule_new_game(home_team_id:int, away_team_id:int, game_date:str, game_start_time:str, stadium_id:int):
    return schedule_game(home_team_id, away_team_id, game_date, game_start_time, stadium_id)

@app.post("/update_game_scores")
def update_scores_for_game(game_id:int, home_team_score:int, away_team_score:int):
    return update_game_scores(game_id, home_team_score, away_team_score)

@app.post("/create_weekly_games_of_interest")
def create_week(week_start_date:str):
    return create_weekly_games_of_interest(week_start_date)

@app.post("/assign_game_to_week")
def assign_game(weekly_games_of_interest_id:int, game_id:int):
    return assign_game_to_week(weekly_games_of_interest_id, game_id)

@app.get("/get_weekly_games_of_interest")
def get_weekly_games(week_start_date:str = None, app_user_id:int = None):
    return get_weekly_games_of_interest(week_start_date, app_user_id)

@app.post("/make_prediction")
def save_prediction(app_user_id:int, game_id:int, predicted_winner_team_id:int, predicted_margin:int):
    return make_prediction(app_user_id, game_id, predicted_winner_team_id, predicted_margin)

@app.get("/get_game_results")
def get_results_for_game(game_id:int):
    return get_game_results(game_id=game_id)

@app.get("/get_weekly_leaderboard")
def weekly_leaderboard(week_start_date:str = None):
    return get_weekly_leaderboard(week_start_date)

@app.get("/get_team_roster")
def team_roster(team_id:int, roster_year:int = None):
    return get_team_roster(team_id, roster_year)

@app.get("/get_team_schedule")
def team_schedule(team_id:int, season_year:int = None, home_away:str = None):
    return get_team_schedule(team_id, season_year, home_away)

# Week 14 example endpoint
@app.get("/api/teams")
def get_teams(conference: str = None):
    teams = get_all_teams_by_conference(conference)
    return {"teams": teams}
