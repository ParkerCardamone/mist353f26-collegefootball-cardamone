from get_db_connection import get_db_connection

def update_game_scores(game_id: int, home_team_score: int, away_team_score: int):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute("execute procUpdateGameScores %s, %s, %s", (game_id, home_team_score, away_team_score))
        connection.commit()
        return {"GameID": game_id, "HomeScore": home_team_score, "AwayScore": away_team_score}
    finally:
        cursor.close()
        connection.close()
