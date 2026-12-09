from get_db_connection import get_db_connection

def remove_favorite_team(app_user_id: int, team_id: int):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("execute procRemoveFavoriteTeam %s, %s", (app_user_id, team_id))
        connection.commit()
        return {"AppUserID": app_user_id, "TeamID": team_id}
    finally:
        cursor.close()
        connection.close()
