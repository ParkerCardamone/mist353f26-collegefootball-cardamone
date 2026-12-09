import pymssql
from get_db_connection import get_db_connection

def get_weekly_leaderboard(week_start_date:str = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    #Fetch the weekly leaderboard (all filters are optional)
    try:
        cursor.execute("execute procGetWeeklyLeaderboard @weekStartDate = %s", (week_start_date,))
        leaderboard = cursor.fetchall()
    finally:
        cursor.close()
        connection.close()

    # Process the leaderboard data
    for row in leaderboard:
        row['LeaderboardRank'] = row['LeaderboardRank']
        row['AppUserID'] = row['AppUserID']
        row['FirstName'] = row['FirstName']
        row['LastName'] = row['LastName']
        row['NumberOfCorrectPredictions'] = row['NumberOfCorrectPredictions']
        row['TotalDifferenceFromPredictedMargins'] = row['TotalDifferenceFromPredictedMargins']

    return leaderboard
