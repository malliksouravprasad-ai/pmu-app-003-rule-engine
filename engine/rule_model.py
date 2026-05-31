"""Data models for APP-003 Rule Engine."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from uuid import uuid4

VALIDATION_TYPES = [
    "required", "type_check", "range_check", "pattern_check",
    "compare_columns", "dependency_check", "consistency_check",
]
CALCULATION_TYPES = ["arithmetic", "conditional", "percentage", "score"]
ALL_RULE_TYPES = VALIDATION_TYPES + CALCULATION_TYPES

SEVERITY_LEVELS = ["error", "warning", "info"]

COMPARE_OPS = {
    "eq":  "= equals",
    "neq": "≠ not equal",
    "gt":  "> greater than",
    "gte": "≥ greater or equal",
    "lt":  "< less than",
    "lte": "≤ less or equal",
}

ARITH_OPS = {
    "add":         "A + B",
    "subtract":    "A − B",
    "multiply":    "A × B",
    "divide":      "A ÷ B",
    "divide_pct":  "(A ÷ B) × 100",
}

TYPE_OPTIONS = ["numeric", "positive_numeric", "integer", "date", "text"]

PATTERN_PRESETS = {
    "udise_code":    ("^\\d{11}$",      "UDISE Code (11 digits)"),
    "phone_number":  ("^[6-9]\\d{9}$",  "Phone Number (10 digits)"),
    "email":         ("^[\\w.%+-]+@[\\w.-]+\\.\\w{2,}$", "Email Address"),
    "pincode":       ("^\\d{6}$",        "PIN Code (6 digits)"),
    "year_4digit":   ("^(19|20)\\d{2}$", "4-Digit Year"),
    "custom":        (None,              "Custom Regex"),
}


@dataclass
class Rule:
    rule_id: str = field(default_factory=lambda: uuid4().hex[:8].upper())
    name: str = ""
    rule_type: str = "required"
    severity: str = "error"
    enabled: bool = True
    params: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RuleResult:
    rule_id: str
    rule_name: str
    rule_type: str
    severity: str
    total: int
    passed: int
    failed: int
    fail_pct: float
    status: str               # PASS / FAIL / WARN
    failing_rows: List[int] = field(default_factory=list)
    error_details: List[Dict] = field(default_factory=list)


@dataclass
class RuleJob:
    project_code: str = "PMU"
    filename: str = ""
    artifact_id: str = ""
    rules: List[Rule] = field(default_factory=list)
