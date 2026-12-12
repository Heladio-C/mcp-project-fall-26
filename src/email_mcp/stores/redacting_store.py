"""Step 5: hide email addresses and phone numbers in the text of emails.

RedactingStore wraps any other store. The server asks it for emails as
before, and it passes each result through redact() on the way out, so no
tool can return text that skipped redaction.

The people stay named: sender, to and cc are left as they are, so the model
can still say who wrote to whom. Only the subject, body and snippet are
redacted.
"""

import re

# A regular expression describes a pattern of text. These two match the
# personal details this step hides.
# An email address: letters, digits, dots, plus signs or hyphens, then @,
# then a domain with at least one dot, such as jeff.skilling@enron.com.
EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# A North American phone number: 713-853-6161, 713.853.6161 or
# (713) 853-6161.
# Updated regex to match more phone number formats
PHONE_NUMBER = re.compile(r"""
    \b                # Word boundary
    (?:\(?\d{3}\)?    # Area code with optional parentheses
    [\s./-]?          # Separator (space, dot, slash, or dash)
    \d{3}             # First 3 digits
    [\s./-]?          # Separator (space, dot, slash, or dash)
    \d{4}             # Last 4 digits
    |                 # OR
    \d{10}            # 10 digits in a row (no separators)
    )\b               # Word boundary
""", re.VERBOSE)


def redact(text):
    """Return text with every email address and phone number replaced."""
    if isinstance(text, list):
        # If the text is a list (e.g., 'to' or 'cc'), redact each email address
        return ["[email]" for _ in text]
    elif isinstance(text, str):
        # If the text is a string (e.g., 'sender' or 'body'), redact email addresses and phone numbers
        text = EMAIL_ADDRESS.sub("[email]", text)
        text = PHONE_NUMBER.sub("[phone]", text)
        return text
    else:
        # If the text is neither a list nor a string, return it as is
        return text
    


class RedactingStore:
    """A store that redacts everything another store returns."""

    def __init__(self, store):
        self._store = store
        self.description = f"{store.description}, with personal details redacted"

    def search(self, query, limit):
        results = []
        for summary in self._store.search(query, limit):
            # Copy the dictionary so the wrapped store's own data is not
            # changed, then redact the text fields.
            summary = dict(summary)
            summary["subject"] = redact(summary["subject"])
            summary["snippet"] = redact(summary["snippet"])
            results.append(summary)
        return results

    def get(self, email_id):
        # Get the email from the wrapped store
        email = self._store.get(email_id)
        
        # If no email is found, return None
        if email is None:
            return None
        
        # Copy the email dictionary to avoid modifying the original
        email = dict(email)
        
        # Redact the subject and body fields
        email["subject"] = redact(email["subject"])
        email["body"] = redact(email["body"])
        
        return email