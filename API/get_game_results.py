import pymssql
from datetime import date
from get_db_connection import get_db_connection
def get_game_results(team_id:int = None, season_year:int = None, week_start_date:date = None, game_id:int = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Fetch completed games (all filters are optional)
        cursor.execute("execute procGetGameResults @teamID = %s, @seasonYear = %s, @weekStartDate = %s, @gameID = %s",
            (team_id, season_year, week_start_date, game_id))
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
            "HomeUniversity": each_game["HomeUniversity"],
            "HomeTeam": each_game["HomeTeam"],
            "HomeScore": each_game["HomeScore"],
            "AwayUniversity": each_game["AwayUniversity"],
            "AwayTeam": each_game["AwayTeam"],
            "AwayScore": each_game["AwayScore"],
            "Winner": each_game["Winner"],
            "WinningMargin": each_game["WinningMargin"],
            "StadiumName": each_game["StadiumName"],
            "StadiumCity": each_game["StadiumCity"],
            "StadiumState": each_game["StadiumState"]
        })
    return game_list
