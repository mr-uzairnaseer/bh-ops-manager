# Mailers + KPI's Table Schema

## Table Reference
- **Table ID:** tbl120HR6CE4yiPi9
- **Base ID:** appWIQ3Ulr221EqkB

---

## Field Definitions

| Field Name | Type | Format / Default | Description |
|-----------|------|-----------------|-------------|
| Date Sent | date | ISO YYYY-MM-DD | Date the mailer batch was sent |
| Drive Mailer Link | url | Full URL | Google Drive shareable link to the priced spreadsheet |
| Land Type | multiSelect | Default: `["Recreational"]` | Category of land targeted |
| County | singleLineText | Title case ("Greene" not "GREENE") | Target county |
| State | singleLineText | 2-letter uppercase ("TN" not "Tennessee") | Target state |
| Acres | singleLineText | "10-80 ACRES" | Acreage range targeted |
| Reference # range | singleLineText | "0126-GRE-TN-0001 to 0126-GRE-TN-0128" | First and last reference numbers |
| Mailers Quantity | number | Integer | Row count from source spreadsheet (= number of mailers sent) |
| Mailer Price | currency | Default: $0.59 | Cost per mailer |
| Postage Total | currency | Quantity x Price | Total campaign postage cost |
| Mail Status | singleSelect | Auto-managed | Current campaign status (see lifecycle below) |
| # of Leads | number | Auto-populated | Count of leads linked from Leads table |

---

## Filename Parsing Regex

For extracting metadata from priced spreadsheet filenames:

```python
r'^(.+?)\s+([A-Z]{2})\s+(\d+-\d+)\s+ACRES\s+([A-Z]{3})\s+(\d{4})\s+Priced Direct Mail\.xlsx$'
```

**Capture Groups:**
1. County name (may contain spaces)
2. State abbreviation (2 letters, uppercase)
3. Acreage range (e.g., "10-80")
4. Month abbreviation (3 letters, uppercase, e.g., "JAN")
5. Year (4 digits)

**Example Match:**
`Greene TN 10-80 ACRES JAN 2026 Priced Direct Mail.xlsx`
- Group 1: "Greene"
- Group 2: "TN"
- Group 3: "10-80"
- Group 4: "JAN"
- Group 5: "2026"

---

## Reference # Range Extraction

To find the reference number range from a source spreadsheet:

1. **Find the reference column:** Search all column headers for a match containing "ref", "reference", or "external" (case-insensitive)
2. **First value:** Row 2 (first data row after header)
3. **Last value:** Last non-empty row in that column
4. **Format:** `"{first_value} to {last_value}"`

---

## Mail Status Lifecycle

Statuses are auto-managed by priority. The highest-priority matching rule wins.

| Priority | Rule | Status Value |
|----------|------|-------------|
| 1 (highest) | Date Sent is blank/empty | "Awaiting Approval" |
| 2 | # of Leads >= 1 (regardless of time elapsed) | "Responses Received" |
| 3 | 45+ days since Date Sent AND 0 leads | "No Response" |
| 4 | 30+ days since Date Sent AND 0 leads (but <45 days) | "Campaign Complete" |
| 5 (lowest) | Date Sent populated AND 0-30 days elapsed | "Mail Sent" |

**Status Transition Examples:**
- New record created, no Date Sent -> "Awaiting Approval"
- Aaron sets Date Sent to 2026-02-01 -> "Mail Sent"
- 31 days pass, no leads -> "Campaign Complete"
- 46 days pass, still no leads -> "No Response"
- A lead comes in at any point after Date Sent -> "Responses Received" (overrides time-based statuses)

---

## Operational Rules

### Phased Rollout
When importing multiple mailer records, use phased rollout:
1. Import 1 record first, verify correctness
2. Import 5 records
3. Import 10 records
4. Import all remaining records

### Duplicate Check
Before creating a new record, check for existing records matching ALL of:
- County
- State
- Acres
- Date Sent

If all four match, the record is a duplicate — do not create.

### Default Values
- **Mailer Price:** $0.59 (unless explicitly specified otherwise)
- **Land Type:** `["Recreational"]` (unless explicitly specified otherwise)
- **Mail Status:** Determined by lifecycle rules above (never manually set)
