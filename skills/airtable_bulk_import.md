# Airtable Bulk Import Skill

## Workflow
1. Locate spreadsheets via Google Drive (rclone) or user-provided list
2. Parse filenames: regex r'^(.+?)\s+([A-Z]{2})\s+(\d+-\d+)\s+ACRES\s+([A-Z]{3})\s+(\d{4})\s+Priced Direct Mail\.xlsx$'
3. Download and analyze each: row count + Reference # range
4. Generate Google Drive shareable link via rclone
5. Check for duplicates (County + State + Acres + Date Sent)
6. Create Airtable records in Mailers table (tbl120HR6CE4yiPi9)
7. Phased rollout: 1 → 5 → 10 → all remaining

## Field Mappings
- Date Sent: today (YYYY-MM-DD)
- Drive Mailer Link: shareable Google Drive link
- Land Type: ["Recreational"]
- County: title case
- State: 2-letter uppercase
- Acres: "10-80 ACRES"
- Reference # range: first to last ref ID
- Mailers Quantity: row count
- Mailer Price: $0.59
- Postage Total: Quantity × $0.59

## Reference # Range
Find header containing "ref"/"reference"/"external". First = row 2, Last = last row.

## Status Updater
Run daily. Priority order:
1. No Date Sent → "Awaiting Approval"
2. Leads >= 1 → "Responses Received"
3. 45+ days, 0 leads → "No Response"
4. 30+ days → "Campaign Complete"
5. 0-30 days → "Mail Sent"
