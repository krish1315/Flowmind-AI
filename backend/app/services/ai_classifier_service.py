from openai import OpenAI

from app.config import OPENAI_API_KEY

client = OpenAI(api_key=OPENAI_API_KEY)


def classify_document(subject, filename, snippet):

    prompt = f"""
    Classify this document into ONE folder category.

    Possible categories:
    - Study
    - Assignments
    - PPTs
    - Finance
    - Invoices
    - Resume
    - Personal
    - AI
    - DBMS
    - Others

    Subject: {subject}
    Filename: {filename}
    Snippet: {snippet}

    Return ONLY the category name.
    """

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    category = response.choices[0].message.content.strip()

    return category