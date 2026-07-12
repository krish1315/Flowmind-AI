from app.ai.pipeline.flowmind_pipeline import (
    analyze_text
)


sample = """
URGENT:
Submit AI assignment before Friday 11 PM.
Meeting on Monday at 4:30 PM on Zoom.
"""


result = analyze_text(sample)

print("\nAI RESULT:\n")

print(result)