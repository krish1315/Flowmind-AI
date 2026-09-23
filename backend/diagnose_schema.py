
from sqlalchemy import text
from app.database.database import engine, DATABASE_URL

print(f"DATABASE_URL: {DATABASE_URL}\n")

with engine.connect() as conn:
    # 1. Search path
    sp = conn.execute(text("SHOW search_path")).fetchall()
    print(f"search_path: {sp}")

    # 2. Find calendar_events in all schemas
    rows = conn.execute(text(
        "SELECT table_schema, table_name FROM information_schema.tables "
        "WHERE table_name = 'calendar_events' ORDER BY table_schema"
    )).fetchall()
    print(f"\ncalendar_events found in schemas: {rows}")

    # 3. For each found table, list columns with types
    for (schema, tname) in rows:
        cols = conn.execute(text(
            "SELECT column_name, data_type, is_nullable, column_default "
            "FROM information_schema.columns "
            "WHERE table_schema = :s AND table_name = :t "
            "ORDER BY ordinal_position"
        ), {"s": schema, "t": tname}).fetchall()
        print(f"\n--- Schema: {schema}.{tname} ({len(cols)} columns) ---")
        for c in cols:
            print(f"  {c.column_name:30s} {c.data_type:20s} nullable={c.is_nullable} default={c.column_default}")
        has_gmail = any(c.column_name == "gmail_message_id" for c in cols)
        print(f"  -> has gmail_message_id? {has_gmail}")

    # 4. Check unique constraint / indexes
    print("\n--- Constraints & indexes on public.calendar_events (if exists) ---")
    idx = conn.execute(text(
        "SELECT schemaname, tablename, indexname, indexdef FROM pg_indexes "
        "WHERE tablename = 'calendar_events' ORDER BY schemaname, indexname"
    )).fetchall()
    for row in idx:
        print(f"  {row.schemaname}.{row.tablename} -> {row.indexname}")
        print(f"     {row.indexdef}")
