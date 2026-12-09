import pymssql
from get_db_connection import get_db_connection
def get_team_roster(team_id:int, roster_year:int = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Fetch the team's players for the year (no year = all years)
        cursor.execute("execute procGetTeamRoster @teamID = %s, @rosterYear = %s", (team_id, roster_year))
        players = cursor.fetchall() #multiple rows returned (one row per player)
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    #Convert the list of players to a list of dictionaries
    player_list = []

    for each_player in players:
        player_list.append({
            "UniversityName": each_player["UniversityName"],
            "TeamName": each_player["TeamName"],
            "RosterYear": each_player["RosterYear"],
            "PlayerID": each_player["PlayerID"],
            "PlayerName": each_player["PlayerName"],
            "Positions": each_player["Positions"]
        })
    return player_list
