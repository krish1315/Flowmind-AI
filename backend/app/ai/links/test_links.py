from app.ai.links.extract_links import extract_links


sample = """
Submit assignment before Friday.

Google Form:
https://forms.gle/abc123

Meeting Link:
https://meet.google.com/xyz-123

Drive File:
https://drive.google.com/file/d/123
"""

results = extract_links(sample)

print(results)