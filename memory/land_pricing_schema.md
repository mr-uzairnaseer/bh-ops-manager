# Land Pricing Schema — Control Spreadsheet and Pipelines

## Primary Control Spreadsheet
**Name:** 2026 Market Selection -> Prime Data tab
**Spreadsheet ID:** 1VR4HUwQdXlwXdoc931doWm5XTDSTxruUzYHRYRsLyDw

## Column Assignments

| Column | Purpose | Pipeline |
|--------|---------|----------|
| N | Source spreadsheet (input, read-only) — contains hyperlink to source file | Both (read) |
| E | Ready for SMS | SMS only |
| F | Ready for Mail | V6 only |
| G | Ready for Cold Call | V6 only |
| H | Completed Subdivide Analysis | V6 only |

## Row Eligibility Rules
A row is eligible for processing when:
1. The relevant output column is blank (E for SMS, F/G/H for V6)
2. Column N has a valid hyperlink to a source spreadsheet

**Stop Condition:** Stop scanning after 20 consecutive blank rows in Column N.

---

## Google Drive Base Path
```
BH LAND GROUP/11 - Marketing/2026 Markets (Unpriced + Priced)/
```

### Pipeline-Specific Folders

| Pipeline | Folder Path |
|----------|-------------|
| SMS Priced | `2026 SMS Priced/` |
| Direct Mail Priced | `2026 Direct Mail Priced/` |
| Cold Call Priced | `2026 Cold Call Priced/` |
| Subdivide PDF | `2026 Direct Mail Priced/` (same as Direct Mail) |

---

## Pipeline Isolation Rules

### SMS and V6 Are Completely Independent
- Never cross-reference between SMS and V6 pipelines
- Column E belongs exclusively to SMS
- Columns F, G, H belong exclusively to V6
- `process_market.py` handles SMS pipeline
- `process_market_v6.py` handles V6 pipeline
- These are independent scripts that must not share state

### Zero-Deletion Rule
**NO original columns may be deleted from source spreadsheets.**

The only exception: "Calc Acreage" column may be deleted in the SMS pipeline.

All other columns in source files are sacrosanct. If a column is not needed, ignore it — do not delete it.

### Source File Read-Only Rule
Source files downloaded from Google Drive are **read-only**. Never modify the downloaded source file. All modifications happen in a working copy or output file.

---

## Google Drive Configuration

| Setting | Value |
|---------|-------|
| rclone remote name | `manus_google_drive` |
| rclone config path | `/home/ubuntu/.gdrive-rclone.ini` |

---

## Processing Workflow (SMS Pipeline)

1. Read Prime Data tab to find eligible rows (Column E blank, Column N has hyperlink)
2. Extract hyperlink from Column N to get source spreadsheet URL
3. Download source spreadsheet from Google Drive
4. Process: apply pricing formulas, format output
5. Delete "Calc Acreage" column (only permitted deletion)
6. Upload priced file to `2026 SMS Priced/` folder
7. Mark Column E as complete in Prime Data tab

## Processing Workflow (V6 Pipeline)

1. Read Prime Data tab to find eligible rows (Column F/G/H blank, Column N has hyperlink)
2. Extract hyperlink from Column N to get source spreadsheet URL
3. Download source spreadsheet from Google Drive
4. Process: apply pricing, generate cold call list, run subdivide analysis
5. Upload outputs to respective folders (Direct Mail Priced, Cold Call Priced)
6. Mark Columns F, G, H as complete in Prime Data tab
