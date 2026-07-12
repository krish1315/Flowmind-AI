from datetime import datetime, timedelta


def create_deadline_reminders(
    calendar_service,
    title,
    deadline_date
):

    deadline = datetime.strptime(
        deadline_date,
        "%Y-%m-%d"
    )

    created_events = []

    # 2 DAYS BEFORE
    for days_before in [2, 1]:

        reminder_date = (
            deadline - timedelta(days=days_before)
        )

        event = {
            "summary":
            f"Reminder: {title}",

            "description":
            f"Deadline approaching in "
            f"{days_before} day(s)",

            "start": {
                "dateTime":
                reminder_date.isoformat(),

                "timeZone":
                "Asia/Kolkata"
            },

            "end": {
                "dateTime":
                (reminder_date + timedelta(hours=1))
                .isoformat(),

                "timeZone":
                "Asia/Kolkata"
            }
        }

        created_event = calendar_service.events().insert(
            calendarId="primary",
            body=event
        ).execute()

        created_events.append(created_event)

    # FINAL DEADLINE EVENT
    final_event = {
        "summary":
        f"🚨 FINAL DEADLINE: {title}",

        "description":
        "Last submission day",

        "start": {
            "dateTime":
            deadline.isoformat(),

            "timeZone":
            "Asia/Kolkata"
        },

        "end": {
            "dateTime":
            (deadline + timedelta(hours=1))
            .isoformat(),

            "timeZone":
            "Asia/Kolkata"
        }
    }

    final_created_event = (
        calendar_service.events().insert(
            calendarId="primary",
            body=final_event
        ).execute()
    )

    created_events.append(final_created_event)

    return created_events