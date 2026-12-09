import pymssql
from get_db_connection import get_db_connection
def get_favorite_teams(app_user_id:int):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Fetch the teams the user follows
        cursor.execute("execute procGetFavoriteTeams @appUserID = %s", (app_user_id,))
        teams = cursor.fetchall() #multiple rows returned (one row per team)
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    #Convert the list of teams to a list of dictionaries
    team_list = []

    for each_team in teams:
        team_list.append({
            "TeamID": each_team["TeamID"],
            "UniversityName": each_team["UniversityName"],
            "TeamName": each_team["TeamName"],
            "ConferenceName": each_team["ConferenceName"]
        })
    return team_list
