"""
SecureVault Password Utilities
--------------------------------
- Password strength analysis
- Cryptographically-secure password generation
"""

import math
import re
import secrets
import string
from dataclasses import dataclass
from enum import IntEnum


# ---------------------------------------------------------------------------
# Strength classification
# ---------------------------------------------------------------------------

class StrengthLevel(IntEnum):
    VERY_WEAK = 0
    WEAK      = 1
    MEDIUM    = 2
    STRONG    = 3
    VERY_STRONG = 4


STRENGTH_LABELS = {
    StrengthLevel.VERY_WEAK:   "Very Weak",
    StrengthLevel.WEAK:        "Weak",
    StrengthLevel.MEDIUM:      "Medium",
    StrengthLevel.STRONG:      "Strong",
    StrengthLevel.VERY_STRONG: "Very Strong",
}

STRENGTH_COLORS = {
    StrengthLevel.VERY_WEAK:   "#e74c3c",  # red
    StrengthLevel.WEAK:        "#e67e22",  # orange
    StrengthLevel.MEDIUM:      "#f1c40f",  # yellow
    StrengthLevel.STRONG:      "#2ecc71",  # green
    StrengthLevel.VERY_STRONG: "#00d4aa",  # teal
}


@dataclass
class PasswordAnalysis:
    """Result of analysing a password."""
    password: str
    score: int                  # 0-100
    level: StrengthLevel
    label: str
    color: str
    has_uppercase: bool
    has_lowercase: bool
    has_digits: bool
    has_symbols: bool
    length: int
    entropy_bits: float
    suggestions: list[str]


def analyse_password(password: str) -> PasswordAnalysis:
    """
    Analyse *password* and return a :class:`PasswordAnalysis`.

    Scoring criteria
    ----------------
    - Length         : up to 40 pts  (min 8, ideal 20+)
    - Character sets : up to 40 pts  (10 pts each for upper/lower/digit/symbol)
    - Entropy        : up to 20 pts  (based on estimated bits of entropy)
    - Penalties      : repeated chars, sequential chars, dictionary words
    """
    length = len(password)

    has_upper  = bool(re.search(r"[A-Z]", password))
    has_lower  = bool(re.search(r"[a-z]", password))
    has_digit  = bool(re.search(r"\d",   password))
    has_symbol = bool(re.search(r"[^A-Za-z0-9]", password))

    # --- Length score (0-40) ---
    if length >= 20:
        length_score = 40
    elif length >= 16:
        length_score = 32
    elif length >= 12:
        length_score = 24
    elif length >= 8:
        length_score = 16
    elif length >= 6:
        length_score = 8
    else:
        length_score = max(0, length * 2)

    # --- Character set score (0-40) ---
    charset_score = (
        (10 if has_upper  else 0) +
        (10 if has_lower  else 0) +
        (10 if has_digit  else 0) +
        (10 if has_symbol else 0)
    )

    # --- Entropy estimation ---
    pool = 0
    if has_upper:  pool += 26
    if has_lower:  pool += 26
    if has_digit:  pool += 10
    if has_symbol: pool += 32
    if pool == 0:  pool  = 1

    entropy = length * math.log2(pool)

    if entropy >= 80:
        entropy_score = 20
    elif entropy >= 60:
        entropy_score = 15
    elif entropy >= 40:
        entropy_score = 10
    elif entropy >= 20:
        entropy_score = 5
    else:
        entropy_score = 0

    # --- Penalties ---
    penalty = 0
    # Repeated characters  e.g. "aaa"
    if re.search(r"(.)\1{2,}", password):
        penalty += 10
    # Keyboard sequences  e.g. "qwerty", "12345"
    sequences = ["qwerty", "asdf", "zxcv", "1234", "abcd", "0987"]
    for seq in sequences:
        if seq in password.lower():
            penalty += 10
            break

    raw_score = length_score + charset_score + entropy_score - penalty
    score     = max(0, min(100, raw_score))

    # --- Classify ---
    if score >= 80:
        level = StrengthLevel.VERY_STRONG
    elif score >= 60:
        level = StrengthLevel.STRONG
    elif score >= 40:
        level = StrengthLevel.MEDIUM
    elif score >= 20:
        level = StrengthLevel.WEAK
    else:
        level = StrengthLevel.VERY_WEAK

    # --- Suggestions ---
    suggestions: list[str] = []
    if length < 12:
        suggestions.append("Use at least 12 characters.")
    if not has_upper:
        suggestions.append("Add uppercase letters.")
    if not has_lower:
        suggestions.append("Add lowercase letters.")
    if not has_digit:
        suggestions.append("Add numbers.")
    if not has_symbol:
        suggestions.append("Add symbols (e.g. !@#$%^&*).")
    if length < 8:
        suggestions.append("Password is dangerously short.")

    return PasswordAnalysis(
        password      = password,
        score         = score,
        level         = level,
        label         = STRENGTH_LABELS[level],
        color         = STRENGTH_COLORS[level],
        has_uppercase = has_upper,
        has_lowercase = has_lower,
        has_digits    = has_digit,
        has_symbols   = has_symbol,
        length        = length,
        entropy_bits  = entropy,
        suggestions   = suggestions,
    )


# ---------------------------------------------------------------------------
# Secure password generator
# ---------------------------------------------------------------------------

GENERATED_LENGTH = 24

_ALPHABET = (
    string.ascii_uppercase +
    string.ascii_lowercase +
    string.digits +
    "!@#$%^&*()-_=+[]{}|;:,.<>?"
)

# Guaranteed character pool for at least one of each group
_UPPER   = string.ascii_uppercase
_LOWER   = string.ascii_lowercase
_DIGITS  = string.digits
_SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?"


def generate_secure_password(length: int = GENERATED_LENGTH) -> str:
    """
    Generate a cryptographically-secure random password of *length* characters.

    Guarantees at least one uppercase, one lowercase, one digit, one symbol.
    Uses :func:`secrets.choice` for each character to ensure CSPRNG quality.

    Returns
    -------
    str : The generated password.
    """
    if length < 8:
        raise ValueError("Password length must be at least 8 characters.")

    # Ensure at least one of each required class
    mandatory = [
        secrets.choice(_UPPER),
        secrets.choice(_LOWER),
        secrets.choice(_DIGITS),
        secrets.choice(_SYMBOLS),
    ]

    remaining = [secrets.choice(_ALPHABET) for _ in range(length - len(mandatory))]
    chars = mandatory + remaining

    # Shuffle using secrets-based Fisher-Yates
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]

    return "".join(chars)
