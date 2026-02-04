import pyodbc

def get_connection():
    conn = pyodbc.connect(
        'DRIVER={ODBC Driver 17 for SQL Server};'
        'SERVER=DESKTOP-76VI6UL\SQLEXPRESS;'
        'DATABASE=GameStore;'
        'Trusted_Connection=yes;'
    )
    return conn
