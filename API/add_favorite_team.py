import pymssql
from get_db_connection import get_db_connection
def add_favorite_team(app_user_id:int, team_id:int):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Add the team to the user's favorites (no change if it's already a favorite)
        cursor.execute("execute procAddFavoriteTeam @appUserID = %s, @teamID = %s", (app_user_id, team_id))

        #Save the changes
        connection.commit()
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    return {"AppUserID": app_user_id, "TeamID": team_id}
