
import pandas as pd
import sqlite3
from pathlib import Path


def load_csv(file):
    return pd.read_csv(file)


def load_excel(file):
    return pd.read_excel(file)


def load_sqlite(file):
    connection = sqlite3.connect(file)

    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table'
    """)

    tables = [row[0] for row in cursor.fetchall()]

    connection.close()

    return tables


def get_table_data(file, table_name):
    connection = sqlite3.connect(file)

    data = pd.read_sql_query(
        f'SELECT * FROM "{table_name}"',
        connection
    )

    connection.close()

    return data
