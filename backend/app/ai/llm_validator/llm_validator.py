
import os
import time
from groq import Groq
from groq import RateLimitError
from app.config import GROQ_API_KEY

# Initialize Groq client
client = Groq(
    api_key=GROQ_API_KEY,
)


def generate_email_summary(sender, subject, body):
    """Generate a concise summary of an email using Groq LLM."""
    max_retries = 3
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            prompt = f"""
You are an email summarizer. Create a concise summary (max 3 sentences) of the following email:

Sender: {sender}
Subject: {subject}
Body: {body}

Summary:
"""

            chat_completion = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=200,
            )

            return chat_completion.choices[0].message.content.strip()

        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay * (2 ** attempt)
                print(f"Rate limit hit, waiting {wait_time} seconds before retrying...")
                time.sleep(wait_time)
            else:
                print(f"Rate limit error after {max_retries} retries: {e}")
                return "Could not generate summary due to rate limits."
        except Exception as e:
            print(f"Error in email summary: {e}")
            return "Could not generate summary."
    return "Could not generate summary."


def generate_inbox_summary(emails):
    """Generate an overall summary of the inbox using Groq LLM."""
    max_retries = 3
    retry_delay = 2

    for attempt in range(max_retries):
        try:
            email_list = "\n".join([
                f"- Subject: {email.get('subject', 'N/A')}, Category: {email.get('ai_category', 'N/A')}"
                for email in emails[:10]
            ])

            prompt = f"""
You are an inbox assistant. Create a helpful overview/summary of the user's inbox based on the following emails:

{email_list}

Provide:
1. A 2-3 sentence overview of what's in the inbox
2. 2-3 key suggestions for the user
3. Highlight any urgent items

Keep it concise and helpful.
"""

            chat_completion = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=400,
            )

            return chat_completion.choices[0].message.content.strip()

        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay * (2 ** attempt)
                print(f"Rate limit hit, waiting {wait_time} seconds before retrying...")
                time.sleep(wait_time)
            else:
                print(f"Rate limit error after {max_retries} retries: {e}")
                return "Could not generate inbox summary due to rate limits."
        except Exception as e:
            print(f"Error in inbox summary: {e}")
            return "Could not generate inbox summary."
    return "Could not generate inbox summary."


def validate_unknown_email(sender, subject, body):
    """
    Recheck emails categorized as 'unknown' using Groq LLM.
    Returns True if email is unwanted (promotion, spam, social, OTP, fake), False otherwise.
    """
    max_retries = 3
    retry_delay = 2  # initial delay in seconds
    
    print("========== LLM VALIDATOR START ==========")
    print(f"Sender: {sender}")
    print(f"Subject: {subject}")
    print(f"Body (first 500 chars): {body[:500]}")
    
    for attempt in range(max_retries):
        try:
            prompt = f"""
YOUR TASK: Classify the email as either "UNWANTED" or "IMPORTANT". 

ABSOLUTELY MARK AS UNWANTED:
- Promotions, sales, discounts, marketing
- Social media notifications (Instagram/Twitter/Facebook/LinkedIn/etc. follows, likes, comments, friend requests)
- Spam, phishing, scam, junk
- OTPs/verification codes (unless explicitly for banking, school, or work)
- Newsletters
- Advertisements
- Random forwards
- Any email not related to user's work or personal important matters
- Any email that doesn't require urgent action

ONLY MARK AS IMPORTANT:
- Work assignments
- School/university work
- Meetings
- Bills, invoices, banking
- Important personal messages (friends/family emergency)
- Emails requiring urgent action
- Deadlines for school/work

RULES:
- Reply ONLY with "UNWANTED" or "IMPORTANT"
- No extra words, no explanations
- If there's ANY doubt, mark as UNWANTED
- Social media notifications are ALWAYS UNWANTED

Email:
Sender: {sender}
Subject: {subject}
Body: {body}
"""

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.1,
                max_tokens=10,
            )

            response = chat_completion.choices[0].message.content.strip().upper()
            print(f"LLM Response: {response}")
            result = response == "UNWANTED"
            print(f"Is unwanted: {result}")
            print("========== LLM VALIDATOR END ==========")
            return result

        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay * (2 ** attempt)  # exponential backoff
                print(f"Rate limit hit, waiting {wait_time} seconds before retrying...")
                time.sleep(wait_time)
            else:
                print(f"Rate limit error after {max_retries} retries: {e}")
                return False
        except Exception as e:
            print(f"Error in LLM validator: {e}")
            import traceback
            print(traceback.format_exc())
            return False  # Default to not marking as unwanted if there's an error
    return False


def validate_deadline(sender, subject, body, deadline_raw):
    """
    Validate if a date is a REAL important deadline using Groq LLM.
    Returns True if deadline is important, False otherwise.
    Important deadlines:
    - Assignment/homework submission dates
    - Meeting dates/times
    - Payment due dates
    - Exam/test dates
    - Event RSVP deadlines
    - Work project deadlines
    - Any date that requires the user to take action by that time
    """
    max_retries = 3
    retry_delay = 2  # initial delay in seconds
    
    for attempt in range(max_retries):
        try:
            prompt = f"""
You are a deadline validator. Your task is to determine if a given date in an email is a REAL, IMPORTANT deadline.

IMPORTANT deadlines include:
- Assignment/homework submission deadlines
- Meeting dates/times
- Payment due dates (bills, invoices, fees)
- Exam/test dates
- Event RSVP deadlines
- Work project deadlines
- Application deadlines (college, jobs, etc.)
- Any date that requires the user to take action by that time

NOT IMPORTANT dates:
- Dates the email was sent/received
- Birthdays of casual contacts
- Holiday dates without required action
- Sale/promotion end dates
- Any date that doesn't require the user to do something

Given the following email and date, respond with ONLY "IMPORTANT_DEADLINE" or "NOT_IMPORTANT":
Sender: {sender}
Subject: {subject}
Date found in email: {deadline_raw}
Email Body: {body}
"""

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model="llama-3.3-70b-versatile",
                temperature=0.3,
                max_tokens=20,
            )

            response = chat_completion.choices[0].message.content.strip().upper()
            return response == "IMPORTANT_DEADLINE"

        except RateLimitError as e:
            if attempt < max_retries - 1:
                wait_time = retry_delay * (2 ** attempt)  # exponential backoff
                print(f"Rate limit hit, waiting {wait_time} seconds before retrying...")
                time.sleep(wait_time)
            else:
                print(f"Rate limit error after {max_retries} retries: {e}")
                return False  # Default to not marking as important if there's an error
        except Exception as e:
            print(f"Error in deadline validator: {e}")
            return False  # Default to not marking as important if there's an error
    return False
