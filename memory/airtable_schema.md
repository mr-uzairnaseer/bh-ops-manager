# Airtable Schema

**Base ID:** appWIQ3Ulr221EqkB

---

## TABLE 1: ON-MARKET Prospects

**Table ID:** tblG6Wv1MO7zN8x86

This is the primary table for tracking on-market property prospects found through the Scrappy Model pipeline.

### Fields

| Field Name | Field ID | Type | Notes |
|-----------|----------|------|-------|
| Property Name | (primary) | singleLineText | Primary field |
| Listing URL | — | url | Link to listing |
| County | — | singleLineText | Title case |
| State | — | singleLineText | 2-letter uppercase |
| Acreage | — | number | Total parcel acreage |
| Asking Price | — | currency | Full listing price |
| Asking PPA | — | currency | Asking Price / Acreage |
| Comp PPA | — | currency | Median comp PPA from analysis |
| Multiplier | — | number | Comp PPA / Asking PPA |
| Lot Count | — | number | Modeled number of lots |
| 90% Resale Total | — | currency | Sum of all lot 90% targets |
| Profit | — | currency | 90% Resale Total - Asking Price |
| ROI | — | percent | Profit / Asking Price |
| Status | — | singleSelect | Deal pipeline stage |
| Verdict | — | singleSelect | STRONG BUY / BUY WITH NEGOTIATION / CONDITIONAL / FAIL |
| DOM | — | number | Days on market |
| Road Frontage | — | checkbox | Verified via Land ID |
| Flood Zone % | — | number | Percent of parcel in flood zone |
| Notes | — | multilineText | Free-form analysis notes |
| Land ID Link | — | url | Link to Land ID map |
| Land Portal Link | — | url | Link to Land Portal |
| Google Street View | — | url | Street View link for road frontage |
| Date Added | — | date | ISO YYYY-MM-DD |
| Source | — | singleSelect | Where the listing was found |

---

## TABLE 2: Leads

**Table ID:** tbl5sZfHj1aDEHuVD

This is the table Zapier writes to when new leads enter the system. The subdivision_research_agent reads from this table to trigger automated analysis.

### Fields

| Field Name | Type | Notes |
|-----------|------|-------|
| AI Subdivision Analysis | attachment | PDF/document output from automated research |
| Subdivision Notes | multilineText | Long-form subdivision analysis notes |
| Manus Research Status | singleSelect | Tracks automation status |
| Recommended Agents | multilineText | Agents recommended for the deal/area |

### Manus Research Status Values
- Pending
- In Progress
- Complete
- Failed
- Needs Review

### Zapier Integration
When a new record is created in this table, Zapier fires and triggers the subdivision_research_agent to:
1. Pull parcel data
2. Run Land ID checks
3. Research county rules
4. Generate subdivision feasibility analysis
5. Write results back to AI Subdivision Analysis and Subdivision Notes fields
6. Update Manus Research Status

---

## TABLE 3: Mailers + KPI's

**Table ID:** tbl120HR6CE4yiPi9

Tracks direct mail campaigns, costs, and response metrics.

### Fields

| Field Name | Type | Format/Notes |
|-----------|------|-------------|
| Date Sent | date | ISO YYYY-MM-DD |
| Drive Mailer Link | url | Google Drive shareable link |
| Land Type | multiSelect | Default: ["Recreational"] |
| County | singleLineText | Title case ("Greene" not "GREENE") |
| State | singleLineText | 2-letter uppercase |
| Acres | singleLineText | Format: "10-80 ACRES" |
| Reference # range | singleLineText | Format: "0126-GRE-TN-0001 to 0126-GRE-TN-0128" |
| Mailers Quantity | number | Row count from source spreadsheet |
| Mailer Price | currency | Default: $0.59 |
| Postage Total | currency | Calculated: Quantity x Price |
| Mail Status | singleSelect | Auto-managed by status updater |
| # of Leads | number | Linked field, auto-populated from Leads table |

### Mail Status Allowed Values and Lifecycle

Priority order (highest priority rule wins):

| Priority | Condition | Status |
|----------|-----------|--------|
| 1 | No Date Sent populated | "Awaiting Approval" |
| 2 | # of Leads >= 1 | "Responses Received" |
| 3 | 45+ days since Date Sent, 0 leads | "No Response" |
| 4 | 30+ days since Date Sent | "Campaign Complete" |
| 5 | Date Sent populated, 0-30 days | "Mail Sent" |

---

## TABLE 4: Prime Data (Market Selection)

**Table ID:** tbltx9dlIpuX4GYuC

**Status: READ ONLY — Do NOT create records here during market selection.**

This table contains 120 existing market records used for reference. All new market selection output goes to the Google Sheet ("BH Land Group - Claude Market Research (Private)", Sheet ID: 1HftVs-01KLzYDNpvsQ__vfwc-Rg-4bifSaucUZM3-ho) instead of this table to avoid duplicates.
