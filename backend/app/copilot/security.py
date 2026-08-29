import re
from typing import Tuple

BLOCKED_KEYWORDS = [
    r"\bINSERT\b", r"\bUPDATE\b", r"\bDELETE\b", r"\bDROP\b", r"\bALTER\b",
    r"\bCREATE\b", r"\bTRUNCATE\b", r"\bATTACH\b", r"\bCOPY\b", r"\bEXEC\b",
    r"\bEXECUTE\b", r"\bPRAGMA\b", r"\bGRANT\b", r"\bREVOKE\b"
]

class SQLValidator:
    @staticmethod
    def validate_and_sanitize(query_str: str, default_limit: int = 500) -> Tuple[bool, str]:
        """Validates that a SQL query is strictly read-only and safe to execute."""
        if not query_str or not query_str.strip():
            return False, "SQL query cannot be empty."

        cleaned = query_str.strip()
        if cleaned.endswith(";"):
            cleaned = cleaned[:-1].strip()

        # Check for blocked DDL/DML keywords
        for pattern in BLOCKED_KEYWORDS:
            if re.search(pattern, cleaned, re.IGNORECASE):
                keyword = pattern.replace(r"\b", "").replace("\\", "")
                return False, f"Security Violation: '{keyword}' statements are forbidden. Copilot is strictly read-only."

        # Check that query starts with SELECT or WITH
        first_word = cleaned.split()[0].upper() if cleaned.split() else ""
        if first_word not in ["SELECT", "WITH"]:
            return False, "Security Violation: Only SELECT and WITH (CTE) queries are permitted."

        # Ensure LIMIT clause if missing
        if not re.search(r"\bLIMIT\b\s+\d+", cleaned, re.IGNORECASE):
            cleaned = f"{cleaned} LIMIT {default_limit}"

        return True, cleaned
