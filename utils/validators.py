# Input validation helpers used across controllers and DAOs

import re

def not_empty(s):
    # Return True if s has any non-whitespace characters
    return bool(s and s.strip())

def is_valid_email(email):
    # Regex check: requires some characters, then '@', then some characters, then a '.' and more characters.
    return bool(email and re.match(r"[^@]+@[^@]+\.[^@]+", email))

def is_positive_int(val):
    # Try converting to int and check it's >= 0
    try:
        return int(val) >= 0
    except Exception:
        return False

def is_positive_float(val):
    # Try converting to float and check it's >= 0.0
    try:
        return float(val) >= 0.0
    except Exception:
        return False

# Aliases expected by some controllers
# =====================================

def validate_email(email):
    return is_valid_email(email)

def validate_nonempty(s):
    return not_empty(s)