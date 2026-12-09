from get_db_connection import get_db_connection

def schedule_game(home_team_id: int, away_team_id: int, game_date: str, game_start_time: str, stadium_id: int):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)
    try:
        cursor.execute("""
            declare @gameID int, @message nvarchar(1000);
            execute procScheduleGame @homeTeamID = %s, @awayTeamID = %s,
                @gameDate = %s, @gameStartTime = %s, @stadiumID = %s,
                @gameID = @gameID output, @message = @message output;
            select @gameID as gameID, @message as message;
        """, (home_team_id, away_team_id, game_date, game_start_time, stadium_id))
        result = cursor.fetchone()
        connection.commit()
        return result
    finally:
        cursor.close()
        connection.close()
