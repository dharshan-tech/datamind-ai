
import pandas as pd
import sqlite3
import io
import tempfile
import os


# ==========================================
# READ CSV FILES
# ==========================================

def load_csv(file):
    return pd.read_csv(file)


# ==========================================
# READ EXCEL FILES
# ==========================================

def load_excel(file):
    return pd.read_excel(file)


# ==========================================
# READ SQLITE DATABASE
# ==========================================

def load_sqlite(file):

    connection = sqlite3.connect(file)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type='table'
            ORDER BY name
        """)

        tables = [row[0] for row in cursor.fetchall()]

        return tables

    finally:
        connection.close()


# ==========================================
# READ TABLE DATA
# ==========================================

def get_table_data(file, table_name):

    connection = sqlite3.connect(file)

    try:
        safe_table_name = table_name.replace('"', '""')

        data = pd.read_sql_query(
            f'SELECT * FROM "{safe_table_name}"',
            connection
        )

        return data

    finally:
        connection.close()


# ==========================================
# DOWNLOAD USER DATABASE FROM SUPABASE
# ==========================================

def download_saved_file(supabase, user_uuid, file_name):

    storage_path = f"{user_uuid}/{file_name}"

    response = supabase.storage.from_(
        "user-databases"
    ).download(storage_path)

    return response


# ==========================================
# LIST USER'S SAVED DATABASES
# ==========================================

def list_saved_files(supabase, user_uuid):

    files = supabase.storage.from_(
        "user-databases"
    ).list(user_uuid)

    return [
        item["name"]
        for item in files
        if item.get("name")
    ]


# ==========================================
# OPEN SAVED CSV
# ==========================================

def open_saved_csv(file_bytes):

    return pd.read_csv(
        io.BytesIO(file_bytes)
    )


# ==========================================
# OPEN SAVED EXCEL
# ==========================================

def open_saved_excel(file_bytes):

    return pd.read_excel(
        io.BytesIO(file_bytes)
    )


# ==========================================
# OPEN SAVED SQLITE DATABASE
# ==========================================

def open_saved_sqlite(file_bytes):

    temp_file = tempfile.NamedTemporaryFile(
        suffix=".db",
        delete=False
    )

    try:
        temp_file.write(file_bytes)
        temp_file.close()

        tables = load_sqlite(temp_file.name)

        return tables, temp_file.name

    except Exception:
        temp_file.close()

        if os.path.exists(temp_file.name):
            os.remove(temp_file.name)

        raise


# ==========================================
# OPEN ANY SAVED DATABASE
# ==========================================

def open_saved_database(file_name, file_bytes):

    extension = file_name.lower()

    if extension.endswith(".csv"):

        data = open_saved_csv(file_bytes)

        return {
            "type": "csv",
            "data": data
        }

    elif extension.endswith(".xlsx"):

        data = open_saved_excel(file_bytes)

        return {
            "type": "excel",
            "data": data
        }

    elif extension.endswith((".db", ".sqlite")):

        tables, temp_path = open_saved_sqlite(file_bytes)

        return {
            "type": "sqlite",
            "tables": tables,
            "path": temp_path
        }

    else:

        raise ValueError("Unsupported database file format.")
