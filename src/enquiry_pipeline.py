"""
BrightHome Services - Enquiry-to-Summary Pipeline
LogicFast Day 5 Week 1 Demo

Reads input/sample_enquiries.csv and creates:
  output/cleaned_enquiries.csv
  output/daily_summary.txt

Uses Python standard library only. It does not call an AI service or send messages.
"""

import csv
import re
from collections import Counter
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "input" / "sample_enquiries.csv"
OUTPUT_DIR = BASE_DIR / "output"
CLEANED_FILE = OUTPUT_DIR / "cleaned_enquiries.csv"
SUMMARY_FILE = OUTPUT_DIR / "daily_summary.txt"

REQUIRED_COLUMNS = [
    "Enquiry_ID", "Customer_Name", "Email_Address",
    "Phone_Number", "Submission_Date", "Customer_Message",
]

OUTPUT_COLUMNS = [
    "Enquiry_ID", "Customer_Name", "Email_Address", "Phone_Number",
    "Submission_Date", "Original_Message", "Cleaned_Message", "Category",
    "Urgency", "Human_Review_Required", "Review_Reason",
    "Data_Quality_Issues", "Duplicate_Flag",
]

CATEGORIES = [
    "Home cleaning",
    "Minor household repairs",
    "Customer complaint",
    "Other / Unclear",
]

DATE_FORMATS = (
    "%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y",
    "%b %d, %Y", "%B %d, %Y",
)

EMAIL_PATTERN = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)


def clean_text(value):
    """Trim outer whitespace and reduce repeated internal whitespace."""
    return " ".join((value or "").split())


def normalize_date(value):
    """Return YYYY-MM-DD for supported formats, otherwise an empty value."""
    raw = clean_text(value)
    if not raw:
        return ""
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(raw, date_format).date().isoformat()
        except ValueError:
            continue
    return ""


def classify_enquiry(message):
    """Apply transparent keyword rules in priority order."""
    text = message.lower()

    complaint_terms = (
        "complaint", "unhappy", "terrible service", "nobody has responded",
        "no one has responded", "poor service", "dissatisfied", "not satisfied",
    )
    cleaning_terms = ("clean", "cleaning", "deep clean", "housekeeping")
    repair_terms = (
        "repair", "fix", "broken", "loose", "leak", "leaking", "tap",
        "pipe", "cabinet", "door handle", "plumbing",
    )

    if any(term in text for term in complaint_terms):
        return "Customer complaint"
    if any(term in text for term in cleaning_terms):
        return "Home cleaning"
    if any(term in text for term in repair_terms):
        return "Minor household repairs"
    return "Other / Unclear"


def assess_urgency(message, category):
    """Assess urgency independently from category and review requirement."""
    text = message.lower()

    high_terms = (
        "water is spreading", "floor is getting wet", "leaking badly",
        "water leak", "safety", "danger", "smoke", "fire", "electrical",
    )
    medium_terms = (
        "available", "availability", "book", "booking", "saturday",
        "tomorrow", "today", "complaint", "unhappy", "nobody has responded",
    )

    if any(term in text for term in high_terms):
        return "High"
    if category == "Customer complaint" or any(term in text for term in medium_terms):
        return "Medium"
    return "Low"


def build_review_reasons(message, category, urgency, quality_issues, duplicate):
    """Return readable reasons why staff attention is required."""
    text = message.lower()
    reasons = []

    if category == "Customer complaint":
        reasons.append("Customer complaint requires staff attention")
    if urgency == "High":
        reasons.append("High-urgency situation requires prompt staff assessment")
    if category == "Other / Unclear":
        reasons.append("Request is unclear or outside the listed services")
    if any(term in text for term in ("price", "pricing", "cost", "quote", "discount")):
        reasons.append("Pricing or quote must be confirmed by staff")
    if any(term in text for term in ("book", "booking", "available", "availability")):
        reasons.append("Availability or booking must be confirmed by staff")
    if duplicate:
        reasons.append("Suspected duplicate enquiry")
    if quality_issues:
        reasons.append("Customer record contains data-quality issues")

    return reasons


def read_input():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    with INPUT_FILE.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        headers = reader.fieldnames or []
        missing_headers = [column for column in REQUIRED_COLUMNS if column not in headers]
        if missing_headers:
            raise ValueError(
                "Input CSV is missing required columns: " + ", ".join(missing_headers)
            )
        return list(reader)


def process_records(source_records):
    cleaned_records = []
    seen_duplicate_keys = set()
    processing_errors = []

    for row_number, source in enumerate(source_records, start=2):
        try:
            enquiry_id = clean_text(source.get("Enquiry_ID", ""))
            customer_name = clean_text(source.get("Customer_Name", ""))
            email = clean_text(source.get("Email_Address", "")).lower()
            phone = "".join((source.get("Phone_Number", "") or "").split())
            original_date = clean_text(source.get("Submission_Date", ""))
            normalized_date = normalize_date(original_date)
            original_message = source.get("Customer_Message", "") or ""
            cleaned_message = clean_text(original_message)

            quality_issues = []
            if not enquiry_id:
                quality_issues.append("Missing enquiry ID")
            if not customer_name:
                quality_issues.append("Missing customer name")
            if not email:
                quality_issues.append("Missing email address")
            elif not EMAIL_PATTERN.fullmatch(email):
                quality_issues.append("Invalid email address")
            if not phone:
                quality_issues.append("Missing phone number")
            if not original_date:
                quality_issues.append("Missing submission date")
            elif not normalized_date:
                quality_issues.append("Invalid submission date")
            if not cleaned_message:
                quality_issues.append("Missing customer message")

            category = classify_enquiry(cleaned_message)
            urgency = assess_urgency(cleaned_message, category)

            duplicate_key = (email, cleaned_message.casefold())
            duplicate = bool(
                email and cleaned_message and duplicate_key in seen_duplicate_keys
            )
            if email and cleaned_message:
                seen_duplicate_keys.add(duplicate_key)

            review_reasons = build_review_reasons(
                cleaned_message, category, urgency, quality_issues, duplicate
            )

            cleaned_records.append({
                "Enquiry_ID": enquiry_id,
                "Customer_Name": customer_name,
                "Email_Address": email,
                "Phone_Number": phone,
                "Submission_Date": normalized_date,
                "Original_Message": original_message,
                "Cleaned_Message": cleaned_message,
                "Category": category,
                "Urgency": urgency,
                "Human_Review_Required": "Yes" if review_reasons else "No",
                "Review_Reason": "; ".join(review_reasons),
                "Data_Quality_Issues": "; ".join(quality_issues),
                "Duplicate_Flag": "Yes" if duplicate else "No",
            })

        except Exception as error:
            processing_errors.append(
                f"CSV row {row_number}: {type(error).__name__}: {error}"
            )

    return cleaned_records, processing_errors


def write_cleaned_csv(records):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with CLEANED_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        writer.writerows(records)


def create_summary(source_count, records, processing_errors):
    processed_count = len(records)
    category_counts = Counter(record["Category"] for record in records)
    quality_count = sum(bool(record["Data_Quality_Issues"]) for record in records)
    duplicate_count = sum(record["Duplicate_Flag"] == "Yes" for record in records)
    high_urgency = [record for record in records if record["Urgency"] == "High"]
    review_queue = [
        record for record in records if record["Human_Review_Required"] == "Yes"
    ]

    lines = [
        "BRIGHTHOME SERVICES",
        "DAILY ENQUIRY PROCESSING SUMMARY",
        "=" * 40,
        f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}",
        "",
        "1. PROCESSING OVERVIEW",
        f"Input records: {source_count}",
        f"Successfully processed records: {processed_count}",
        f"Records with data-quality issues: {quality_count}",
        f"Suspected duplicates (retained): {duplicate_count}",
        f"Processing errors / skipped records: {len(processing_errors)}",
        "",
        "2. CATEGORY COUNTS",
    ]

    for category in CATEGORIES:
        lines.append(f"{category}: {category_counts.get(category, 0)}")

    lines.extend(["", "3. HIGH-URGENCY ENQUIRIES (LISTED FIRST)"])
    if high_urgency:
        for record in high_urgency:
            name = record["Customer_Name"] or "Name not provided"
            lines.append(
                f"- {record['Enquiry_ID']} | {name} | {record['Category']} | "
                f"{record['Review_Reason'] or 'High urgency'}"
            )
    else:
        lines.append("None.")

    lines.extend(["", "4. HUMAN REVIEW QUEUE"])
    if review_queue:
        for record in review_queue:
            name = record["Customer_Name"] or "Name not provided"
            reason = record["Review_Reason"] or "Staff review required"
            lines.append(f"- {record['Enquiry_ID']} | {name} | {reason}")
    else:
        lines.append("None.")

    lines.extend([
        "",
        "5. RECORD RECONCILIATION",
        f"Input records ({source_count}) = processed ({processed_count}) "
        f"+ processing errors/skipped ({len(processing_errors)})",
        "All successfully processed records are retained in cleaned_enquiries.csv.",
        "Suspected duplicates are flagged, not deleted.",
        "",
        "6. PROCESSING ERRORS",
    ])
    if processing_errors:
        lines.extend(f"- {error}" for error in processing_errors)
    else:
        lines.append("None.")

    lines.extend([
        "",
        "IMPORTANT HANDLING NOTE",
        "This pipeline uses documented Python keyword rules; it is not AI classification.",
        "The Day 4 V2 prompt is a separate staff-assisted drafting step.",
        "A human must review draft replies before sending. Nothing is auto-sent.",
        "Urgency labels are rule-based triage indicators, not professional safety advice.",
        "",
    ])

    SUMMARY_FILE.write_text("\n".join(lines), encoding="utf-8")


def main():
    print("BrightHome Services - Enquiry-to-Summary Pipeline")
    print("-" * 52)

    source_records = read_input()
    cleaned_records, processing_errors = process_records(source_records)

    write_cleaned_csv(cleaned_records)
    create_summary(len(source_records), cleaned_records, processing_errors)

    print(f"Input records: {len(source_records)}")
    print(f"Successfully processed: {len(cleaned_records)}")
    print(f"Processing errors: {len(processing_errors)}")
    print(f"Cleaned CSV: {CLEANED_FILE}")
    print(f"Daily summary: {SUMMARY_FILE}")

    if len(source_records) != len(cleaned_records) + len(processing_errors):
        raise RuntimeError("Record reconciliation failed.")

    print("Record reconciliation: PASSED")


if __name__ == "__main__":
    main()
