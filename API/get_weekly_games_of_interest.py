import pymssql
from datetime import date
from get_db_connection import get_db_connection
def get_weekly_games_of_interest(week_start_date:date = None, app_user_id:int = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Fetch the week's games of interest (no date = current or next week),
        #with the user's predictions if a user is given
        cursor.execute("execute procGetWeeklyGamesOfInterest @weekStartDate = %s, @appUserID = %s",
            (week_start_date, app_user_id))
        games = cursor.fetchall() #multiple rows returned (one row per game)
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    #Convert the list of games to a list of dictionaries
    game_list = []

    for each_game in games:
        game_list.append({
            "WeekStartDate": each_game["WeekStartDate"],
            "GameID": each_game["GameID"],
            "GameDate": each_game["GameDate"],
            "GameTime": each_game["GameTime"],
            "HomeTeamID": each_game["HomeTeamID"],
            "HomeUniversity": each_game["HomeUniversity"],
            "HomeTeam": each_game["HomeTeam"],
            "AwayTeamID": each_game["AwayTeamID"],
            "AwayUniversity": each_game["AwayUniversity"],
            "AwayTeam": each_game["AwayTeam"],
            "StadiumName": each_game["StadiumName"],
            "StadiumCity": each_game["StadiumCity"],
            "StadiumState": each_game["StadiumState"],
            "HomeScore": each_game["HomeScore"],
            "AwayScore": each_game["AwayScore"],
            "WinnerTeamID": each_game["WinnerTeamID"],
            "PredictionStatus": each_game["PredictionStatus"],
            "PredictedWinnerTeamID": each_game["PredictedWinnerTeamID"],
            "PredictedMargin": each_game["PredictedMargin"],
            "PredictionDateTime": each_game["PredictionDateTime"]
        })
    return game_list
