import os
from uuid import uuid4

import psycopg2
from psycopg2.extras import Json, execute_values

def save_csv_rows(filename, uploaded_at, headers, records):
    import_id = str(uuid4())
    stored_headers = Json(headers)
    rows = (
        (import_id, row_number, filename, uploaded_at, stored_headers, Json(record))
        for row_number, record in enumerate(records, start=1)
    )
    connection = psycopg2.connect(
        os.environ["DATABASE_URL"], connect_timeout=10, sslmode="require"
    )
    try:
        with connection, connection.cursor() as cursor:
            execute_values(cursor, """
                INSERT INTO public.csv_upload_rows (
                    import_id, row_number, filename, uploaded_at, headers, cells
                ) VALUES %s
            """, rows, page_size=1000)
    finally:
        connection.close()
    return import_id
