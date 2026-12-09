from get_db_connection import get_db_connection

def get_all_teams_by_conference(conference: str = None):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)
    try:
        cursor.execute("execute procGetAllTeamsByConference %s", (conference,))
        return cursor.fetchall()
    finally:
        cursor.close()
        connection.close()
