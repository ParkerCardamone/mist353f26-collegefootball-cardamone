import pymssql
from get_db_connection import get_db_connection

def create_weekly_games_of_interest(week_start_date:str):

    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Create a new weekly games of interest record
        cursor.execute("""
            declare @weeklyGamesOfInterestID int;
            execute procCreateWeeklyGamesOfInterest @weekStartDate = %s,
                @weeklyGamesOfInterestID = @weeklyGamesOfInterestID output;
            select @weeklyGamesOfInterestID as weeklyGamesOfInterestID;
        """, (week_start_date,))
        result = cursor.fetchone()
        connection.commit()
    
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    return {"WeeklyGamesOfInterestID": result["weeklyGamesOfInterestID"]}
