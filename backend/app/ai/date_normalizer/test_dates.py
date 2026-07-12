from app.ai.date_normalizer.normalize_dates import (
    normalize_date
)


dates = [
    "tomorrow",
    "Friday 11 PM",
    "next Monday",
    "28 May 2026",
    "today midnight"
]


for d in dates:

    result = normalize_date(d)

    print(f"\nINPUT: {d}")

    print(f"NORMALIZED: {result}")