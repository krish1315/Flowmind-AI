
from sqlalchemy import text
from app.database.database import engine

# This is the EXACT query pattern that failed in google_calendar_service.py line 515:
# SELECT * FROM calendar_events WHERE user_email = ? AND gmail_message_id = ? LIMIT 1
TEST_QUERY = text("""
    SELECT id, user_email, gmail_message_id, status, calendar_eligible
    FROM calendar_events
    WHERE user_email = :uemail AND gmail_message_id = :gmsgid
    LIMIT 1
""")

with engine.connect() as conn:
    result = conn.execute(TEST_QUERY, {
        "uemail": "patelkrish131506@gmail.com",
        "gmsgid": "19fe76f02bdd87b5"   # exact gmail_message_id from the original error log
    })
    row = result.fetchone()
    if row:
        print(f"SUCCESS: Query worked! Row found: id={row.id}, status={row.status}, eligible={row.calendar_eligible}")
    else:
        # If no row matches, the query still executed successfully (no UndefinedColumn error)
        # which is what we want - column resolves now.
        print("SUCCESS: Query executed WITHOUT UndefinedColumn error. (No matching row, which is fine.)")

    # Bonus: run the drive_uploads equivalent too (was also failing due to tx abort cascade)
    q2 = text("SELECT id, gmail_message_id, status FROM drive_uploads WHERE gmail_message_id = :gmid LIMIT 1")
    r2 = conn.execute(q2, {"gmid": "19fe76f02bdd87b5"}).fetchall()
    print(f"SUCCESS: drive_uploads gmail_message_id query also works. Rows matched: {len(r2)}")
