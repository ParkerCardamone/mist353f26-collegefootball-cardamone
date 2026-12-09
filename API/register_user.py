import pymssql
from get_db_connection import get_db_connection
from passwords import hash_password
def register_user(first_name:str, last_name:str, app_user_email:str, app_user_password:str, app_user_role:str = "User"):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Register the user; the new AppUserID comes back through the output parameter
        cursor.execute("""
            declare @appUserID int;
            execute procRegisterUser @firstName = %s, @lastName = %s, @appUserEmail = %s,
                @appUserPassword = %s, @appUserRole = %s, @appUserID = @appUserID output;
            select @appUserID as AppUserID;
            """, (first_name, last_name, app_user_email, hash_password(app_user_password), "User"))
        result = cursor.fetchone() #single row returned

        #Save the changes
        connection.commit()
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    return {"AppUserID": result["AppUserID"]}
