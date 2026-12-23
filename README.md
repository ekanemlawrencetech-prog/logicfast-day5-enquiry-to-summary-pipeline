# BrightHome Services — Enquiry-to-Summary Pipeline

LogicFast Day 5 Week 1 Demo

## Overview

This project demonstrates a small, rerunnable enquiry-processing pipeline for the fictional business BrightHome Services. It reads a CSV of customer enquiries, cleans selected fields, checks data quality, applies transparent Python keyword rules to categorise enquiries and assess urgency, flags records requiring human review, and generates a separate daily summary.

The sample dataset contains 18 fictional enquiries.

## Pipeline flow

```text
input/sample_enquiries.csv
          |
          v
src/enquiry_pipeline.py
          |
          +----> output/cleaned_enquiries.csv
          |
          +----> output/daily_summary.txt
```

The Day 4 V2 customer-response prompt is included separately in `prompts/customer_response_prompt_v2.txt`. It is a staff-assisted drafting step; it is not called by the Python pipeline.

## Project structure

```text
BrightHome_Enquiry_Pipeline/
├── input/
│   └── sample_enquiries.csv
├── output/
│   ├── cleaned_enquiries.csv
│   └── daily_summary.txt
├── src/
│   └── enquiry_pipeline.py
├── tests/
│   └── test_pipeline.py
├── prompts/
│   └── customer_response_prompt_v2.txt
├── documentation/
│   ├── delivery_note.pdf
│   └── walkthrough/
│       └── screenshots/
└── README.md
```

## Requirements

- Python 3
- No third-party Python packages are required to run the pipeline. It uses the Python standard library.

## How to run

1. Keep the project folder structure intact.
2. Open PowerShell in the `BrightHome_Enquiry_Pipeline` project root folder.
3. Run:

   ```powershell
   python src\enquiry_pipeline.py
   ```

4. Open the `output` folder to inspect the generated files.

The script reads `input/sample_enquiries.csv` and regenerates the two output files. It does not overwrite the original input CSV.

## Input format

The input CSV must contain these column headers:

- `Enquiry_ID`
- `Customer_Name`
- `Email_Address`
- `Phone_Number`
- `Submission_Date`
- `Customer_Message`

The script accepts the documented date formats in its source code and standardises valid dates to `YYYY-MM-DD`.

## Processing rules

### Cleaning and validation

- Trims leading/trailing whitespace and reduces repeated spaces in text fields.
- Trims whitespace from phone values without inventing or changing missing digits.
- Converts email addresses to lowercase and checks their format.
- Standardises supported dates to `YYYY-MM-DD`; invalid or missing dates are flagged and the normalized date is left blank.
- Retains the original customer message alongside the cleaned message.
- Flags missing or invalid values in `Data_Quality_Issues`.

### Categories

Each record receives one category:

1. Home cleaning
2. Minor household repairs
3. Customer complaint
4. Other / Unclear

The script uses documented keyword rules, with complaint terms checked before cleaning and repair terms. This is rule-based classification, not AI classification.

### Urgency

Urgency is assessed separately as High, Medium, or Low. High is reserved for defined safety or active-damage indicators in the current rule set. Booking/availability requests and complaints are generally Medium; ordinary enquiries are generally Low.

### Human review and duplicates

A record is marked for human review when the rules identify a complaint, high urgency, unclear/out-of-scope request, pricing or booking confirmation need, data-quality issue, or suspected duplicate.

Suspected duplicates are identified using the normalized email address and cleaned message. They are retained and flagged, not deleted. This method only identifies exact matches on those two normalized values.

## Outputs

### `output/cleaned_enquiries.csv`

Contains one output row per successfully processed input row, including:

- Original and cleaned message
- Normalized contact/date fields
- Category and urgency
- Human-review flag and reason
- Data-quality issues
- Duplicate flag

### `output/daily_summary.txt`

Contains the processing overview, category counts, high-urgency list, separate human-review queue, record reconciliation, and processing errors.

## First test run

The first verified run processed all 18 input records:

- 18 processed; 0 processing errors
- Home cleaning: 8
- Minor household repairs: 5
- Customer complaint: 2
- Other / Unclear: 3
- 4 records with data-quality issues
- 1 suspected duplicate retained
- 2 high-urgency enquiries

Category counts total 18. The original input CSV remained unchanged.

## Scope and limitations

- This is a demonstration pipeline using fictional data.
- Classification, urgency, and review flags are based on keyword rules. They can miss context, misinterpret wording, or place unfamiliar requests in Other / Unclear.
- Urgency labels are triage indicators, not professional safety advice.
- The pipeline does not use an AI service, send emails/messages, contact customers, set prices, confirm availability, or confirm bookings.
- The Day 4 V2 prompt is a separate staff-assisted draft-reply tool. A human must review drafts before sending; nothing is auto-sent.
- Staff should review flagged records and validate the rules against approved real-world examples before operational use.

## Traceability

The original input, Python source, cleaned output, summary, and Day 4 V2 prompt are stored separately so each stage can be inspected. Suspected duplicates and records with data-quality issues are retained and labelled rather than silently removed.

## Automated tests

The project includes 11 standard-library unit tests covering record counts, unique IDs, category counts, complaint priority, urgency, booking review, duplicate retention, data-quality flags, date normalization, original-message preservation, and output generation.

Run the tests from the project root folder:

```powershell
python -m unittest discover -s tests -v
```

The verified test run completed with 11 tests passing.
