import re

SSN_PATTERN = re.compile(r"\b\d{3}-\d{2}-\d{4}(?!\d)")

SENSITIVE_KEYWORDS = [
    "tax", "ssn", "social security", "passport", "bank statement",
    "bank_statement", "medical", "prescription", "diagnosis",
    "divorce", "legal", "contract", "will", "deed", "insurance claim",
    "insurance_claim", "salary", "payslip", "pay stub", "pay_stub",
    "routing number", "routing_number", "account number", "account_number",
]


def is_sensitive(filename: str) -> bool:
    lowered = filename.lower()
    if SSN_PATTERN.search(filename):
        return True
    return any(keyword in lowered for keyword in SENSITIVE_KEYWORDS)
