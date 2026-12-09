import pymssql
from get_db_connection import get_db_connection
from passwords import verify_password
from fastapi import HTTPException
def authenticate_user(app_user_email:str, app_user_password:str):
    connection = get_db_connection()
    cursor = connection.cursor(as_dict=True)

    try:
        #Check the email and password (the procedure raises an error if they don't match)
        cursor.execute("execute procAuthenticateUser @appUserEmail = %s", (app_user_email,))
        user = cursor.fetchone() #single row returned
    finally:
        #Close the cursor and connection (runs even if the procedure raises an error)
        cursor.close()
        connection.close()

    if not user or not verify_password(app_user_password, user["PasswordHash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    #Convert the user to a dictionary (the password is never returned)
    return {
        "AppUserID": user["AppUserID"],
        "FirstName": user["FirstName"],
        "LastName": user["LastName"],
        "AppUserEmail": user["AppUserEmail"],
        "AppUserRole": user["AppUserRole"]
    }
