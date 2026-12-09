import pymssql
from get_db_connection import get_db_connection
def make_prediction(app_user_id:int, game_id:int, predicted_winner_team_id:int, predicted_margin:int):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Save (or update) the prediction; the GamePredictionID comes back through the output parameter
        cursor.execute("""
            declare @gamePredictionID int;
            execute procMakePrediction @appUserID = %s, @gameID = %s, @predictedWinnerTeamID = %s,
                @predictedMargin = %s, @gamePredictionID = @gamePredictionID output;
            select @gamePredictionID as GamePredictionID;
            """, (app_user_id, game_id, predicted_winner_team_id, predicted_margin))
        result = cursor.fetchone() #single row returned

        #Save the changes
        connection.commit()
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    return {"GamePredictionID": result["GamePredictionID"]}
