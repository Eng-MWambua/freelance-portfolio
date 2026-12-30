#!/usr/bin/env python3
"""
clean_spreadsheet.py — a small, dependency-free CSV cleanup example.

This is a personal sample project (not a client engagement). It shows the
kind of deterministic cleanup I do for messy spreadsheet exports:

  * trim and normalise text
  * lowercase and validate email addresses
  * parse mixed date formats into YYYY-MM-DD
  * parse currency-like amounts into plain numbers
  * merge duplicate rows and fill missing values from duplicates
  * write a clean CSV plus a short summary report

Usage:
    python3 clean_spreadsheet.py messy_customers.csv clean_customers.csv
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
DATE_FORMATS = (
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d-%m-%Y",
    "%m-%d-%Y",
    "%d/%m/%y",
    "%m/%d/%y",
    "%d-%m-%y",
    "%m-%d-%y",
    "%b %d, %Y",
    "%B %d, %Y",
    "%d %b %Y",
    "%d %B %Y",
)
OUTPUT_COLUMNS = ["name", "email", "signup_date", "amount", "email_valid"]


@dataclass
class Row:
    name: str = ""
    email: str = ""
    signup_date: str = ""
    amount: str = ""
    source_order: int = 0
    email_valid: str = ""

    def completeness(self) -> int:
        return sum(1 for value in (self.name, self.email, self.signup_date, self.amount) if value)


def clean_text(value: str | None) -> str:
    return re.sub(r"\s+", " ", (value or "").strip())


def clean_name(value: str | None) -> str:
    text = clean_text(value)
    # Keep short all-caps initialisms (e.g. "M.") intact; title-case the rest.
    parts = []
    for word in text.split(" "):
        if len(word) <= 2 and word.endswith("."):
            parts.append(word.upper())
        else:
            parts.append(word[:1].upper() + word[1:].lower() if word else word)
    return " ".join(parts)


def clean_email(value: str | None) -> str:
    return clean_text(value).lower()


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_RE.match(email))


def normalize_date(value: str | None) -> str:
    text = clean_text(value).replace("Sept ", "Sep ")
    if not text:
        return ""
    text = text.replace("T00:00:00", "")
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return ""


def normalize_amount(value: str | None) -> str:
    text = clean_text(value).replace("$", "").replace(",", "").strip()
    if not text or text.upper() in {"N/A", "NA", "-", "NULL", "NONE"}:
        return ""
    try:
        number = Decimal(text)
    except InvalidOperation:
        return ""
    return f"{number.quantize(Decimal('0.01'))}"


def normalize_row(raw: dict[str, str], order: int) -> Row:
    return Row(
        name=clean_name(raw.get("name")),
        email=clean_email(raw.get("email")),
        signup_date=normalize_date(raw.get("signup_date")),
        amount=normalize_amount(raw.get("amount")),
        source_order=order,
    )


def merge_groups(rows: list[Row]) -> tuple[list[Row], dict[str, int]]:
    """Group rows by normalized email, or by name when email is empty."""
    groups: dict[str, list[Row]] = {}
    anonymous: list[Row] = []
    for row in rows:
        if row.email:
            groups.setdefault(row.email, []).append(row)
        elif row.name:
            groups.setdefault("name:" + row.name.lower(), []).append(row)
        else:
            anonymous.append(row)

    merged: list[Row] = []
    stats = {"input_rows": len(rows), "duplicates_removed": 0, "invalid_emails": 0}
    for key, group in groups.items():
        # Keep the most complete row, then fill any gaps from its duplicates.
        base = max(group, key=lambda r: (r.completeness(), -r.source_order))
        for other in group:
            if other is base:
                continue
            for field_name in ("name", "email", "signup_date", "amount"):
                if not getattr(base, field_name) and getattr(other, field_name):
                    setattr(base, field_name, getattr(other, field_name))
        stats["duplicates_removed"] += len(group) - 1
        merged.append(base)

    merged.extend(anonymous)
    for row in merged:
        row.email_valid = "yes" if is_valid_email(row.email) else "no"
        if row.email_valid == "no":
            stats["invalid_emails"] += 1
    return merged, stats


def read_rows(path: Path) -> list[Row]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("Input file has no header row.")
        missing = {"name", "email", "signup_date", "amount"} - set(reader.fieldnames)
        if missing:
            raise ValueError(f"Input is missing required columns: {', '.join(sorted(missing))}")
        rows = [normalize_row(raw, index) for index, raw in enumerate(reader)]
        # Skip fully blank rows left behind by spreadsheet exports.
        return [row for row in rows if any((row.name, row.email, row.signup_date, row.amount))]


def write_clean(rows: list[Row], path: Path) -> None:
    rows.sort(key=lambda r: (r.name.lower(), r.email))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: getattr(row, column) for column in OUTPUT_COLUMNS})


def write_summary(rows: list[Row], stats: dict[str, int], path: Path) -> None:
    emails = Counter(r.email for r in rows if r.email)
    duplicate_emails = {email: count for email, count in emails.items() if count > 1}
    lines = [
        "Spreadsheet cleanup summary",
        "===========================",
        f"Input rows:            {stats['input_rows']}",
        f"Duplicates removed:    {stats['duplicates_removed']}",
        f"Rows in clean output:  {len(rows)}",
        f"Rows with invalid email: {stats['invalid_emails']}",
        f"Remaining duplicate emails: {len(duplicate_emails)}",
        "",
        "Clean output columns: " + ", ".join(OUTPUT_COLUMNS),
        "",
        "Notes:",
        "- Dates are normalised to YYYY-MM-DD; unparseable dates are left blank.",
        "- Amounts are plain decimals with two places; invalid/blank values are left blank.",
        "- Duplicate rows are merged by email (or by name when email is missing).",
        "- Rows with invalid email addresses are kept but flagged email_valid=no.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean and de-duplicate a messy customer CSV.")
    parser.add_argument("input", type=Path, help="Path to the messy CSV file")
    parser.add_argument("output", type=Path, help="Path for the cleaned CSV file")
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Input file not found: {args.input}", file=sys.stderr)
        return 1
    try:
        rows = read_rows(args.input)
    except ValueError as error:
        print(f"Could not read input: {error}", file=sys.stderr)
        return 1

    merged, stats = merge_groups(rows)
    write_clean(merged, args.output)
    summary_path = args.output.with_name(args.output.stem + "_summary.txt")
    write_summary(merged, stats, summary_path)
    print(f"Wrote {len(merged)} clean rows to {args.output}")
    print(f"Wrote summary to {summary_path}")
    print(f"Removed {stats['duplicates_removed']} duplicate row(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
