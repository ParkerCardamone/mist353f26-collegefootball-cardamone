import pymssql
from get_db_connection import get_db_connection
def get_team_schedule(team_id:int, season_year:int = None, home_away:str = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Fetch the team's schedule (no year = all seasons; home_away = 'Home', 'Away', or none for both)
        cursor.execute("execute procGetTeamSchedule @teamID = %s, @seasonYear = %s, @homeAway = %s",
            (team_id, season_year, home_away))
        games = cursor.fetchall() #multiple rows returned (one row per game)
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    #Convert the list of games to a list of dictionaries
    game_list = []

    for each_game in games:
        game_list.append({
            "GameID": each_game["GameID"],
            "GameDate": each_game["GameDate"],
            "GameTime": each_game["GameTime"],
            "HomeAway": each_game["HomeAway"],
            "OpponentUniversity": each_game["OpponentUniversity"],
            "OpponentTeam": each_game["OpponentTeam"],
            "StadiumName": each_game["StadiumName"],
            "StadiumCity": each_game["StadiumCity"],
            "StadiumState": each_game["StadiumState"],
            "TeamScore": each_game["TeamScore"],
            "OpponentScore": each_game["OpponentScore"],
            "Result": each_game["Result"]
        })
    return game_list
