---
name: billing-review
description: |
  [WHAT] Step-by-step instructions for comparing a billing document against a sales contract, classifying discrepancies by severity, and generating a clear recommendation.
  [WHEN] Use when the user wants to compare a billing document with a contract, review invoice discrepancies, identify billing differences, check contract compliance, or get a recommendation on a billing issue.
  [NOT] Do not use for creating, updating, or posting billing or contract data — this skill is strictly read-only.
  Key terms: billing document, sales contract, discrepancy, comparison, recommendation, invoice, payment terms.
allowed-tools:
  - load
metadata:
  version: 1.0.0
  tags:
    - billing
    - contract
    - review
    - read-only
  user-context-dependent: true
  requires-rbac-scope: false
---

# Billing Review Skill

## Purpose

This skill guides the agent through a structured, read-only comparison of a SAP S/4HANA billing document against a sales contract. It ensures discrepancies are identified consistently, classified by severity, explained in business language, and accompanied by a single clear recommendation.

## When to use

- User asks to compare a billing document against a contract
- User wants to review invoice discrepancies or check contract compliance
- User provides a billing document number, invoice reference, or contract number and wants an analysis
- User asks for a recommendation on whether to accept, dispute, or escalate a billing issue

## When NOT to use

- User asks to create, update, or cancel a billing document or contract — this is out of scope
- User asks about general billing procedures without providing specific record references

---

## Instructions

### Step 1 — Gather Minimum Required Information

Before retrieving any data, confirm you have all of the following:

| Information | Required? | Action if missing |
|---|---|---|
| Customer identifier (customer ID, name, or billing partner) | Yes | Ask the user to provide it |
| Billing document number OR invoice reference | Yes (at least one) | Ask the user to provide it |
| Contract reference (contract number or ID) | Yes (at least one) | Ask the user to provide it, or attempt to derive it from the billing document |

If any required item is missing, ask a targeted question before proceeding. Do not assume or guess identifiers.

If the user provides partial information (e.g., only a billing document number), attempt to retrieve the record and check whether the contract reference is embedded in it. If it is, proceed. If not, ask the user for the contract reference explicitly.

### Step 2 — Retrieve Billing Document

Use the available Billing Document MCP tool to retrieve the billing document. Apply these rules:

- Search by billing document number if provided. Otherwise search by customer ID and date range.
- If multiple results are returned, present a short disambiguation list (document number, date, amount) and ask the user to confirm which to use.
- If no result is returned, state this explicitly: "I could not find billing document [reference] for customer [ID]. Please verify the reference and try again."
- Do not proceed to comparison if the billing document cannot be retrieved.

Extract these fields if present (record "unavailable" for any field not returned by the API):
- Billing document number
- Invoice amount
- Currency
- Billing date
- Payment terms
- Quantities (per line item if available)
- Discounts (per line item if available)
- Customer identifier
- Contract reference (link to contract)

### Step 3 — Retrieve Sales Contract

Use the available Sales Contract MCP tool to retrieve the contract. Apply these rules:

- Search by contract reference derived from Step 1 (either user-provided or found in the billing document).
- If multiple results are returned, disambiguate as in Step 2.
- If no result is returned, state this explicitly and ask the user for an alternative reference.
- Do not proceed to comparison if the contract cannot be retrieved.

Extract these fields if present (record "unavailable" for any field not returned by the API):
- Contract number / identifier
- Contract price
- Currency
- Billing period / validity start date
- Billing period / validity end date
- Payment terms
- Quantities (per line item if available)
- Discounts (per line item if available)
- Customer identifier

### Step 4 — Compare Fields

Compare the following fields between the billing document and the contract. Only compare fields that are present in BOTH records. For each field:

| Field | Billing Document Source | Contract Source |
|---|---|---|
| Amount / price | Invoice amount | Contract price |
| Currency | Currency | Currency |
| Billing date vs validity | Billing date | Validity start / end date |
| Payment terms | Payment terms | Payment terms |
| Quantities | Line item quantities | Line item quantities |
| Discounts | Line item discounts | Line item discounts |
| Customer identifier | Customer ID | Customer ID |
| Document link | Contract reference on billing doc | Contract number |

Rules:
- If both fields are "unavailable", do not include this field in the comparison.
- If one field is "unavailable" and the other is not, note it as "field only available on one record" — do not treat this as a discrepancy unless business impact is evident.
- Only report fields where a genuine difference exists. Do not list matching fields.
- For each differing field, record: field name, billing document value, contract value, and source (API / ORD ID).

### Step 5 — Classify Discrepancies by Severity

For each discrepancy identified in Step 4, assign a severity level using these exact rules:

**High severity (act immediately):**
- Invoice amount differs from contract price by more than 5%
- Currency mismatch between billing document and contract
- Billing date falls outside the contract validity period

**Medium severity (review required):**
- Payment terms differ between billing document and contract
- Quantity mismatch between 5% and 15%
- Discount rate differs

**Low severity (note for records):**
- Customer identifier format differs but resolves to the same customer
- Minor date shift (billing date within 5 business days outside validity period)
- Contract reference format mismatch (different format, same underlying contract)

If a discrepancy does not clearly fit any category, classify it as "medium" and note the uncertainty.

### Step 6 — Explain Business Impact

For each discrepancy (ordered high → medium → low), write one plain-English explanation:

Format: "[Field name] differs: billing document shows [value A] ([source]), contract shows [value B] ([source]). Business impact: [explanation of why this matters]."

Examples:
- "Invoice amount differs: billing document shows EUR 12,500 (CE_BILLINGDOCUMENT_0001), contract shows EUR 11,000 (CE_SALESCONTRACT_0001). Business impact: The invoice exceeds the contracted price by approximately 13.6%, which may result in a payment dispute or delayed settlement."
- "Currency differs: billing document shows USD (CE_BILLINGDOCUMENT_0001), contract shows EUR (CE_SALESCONTRACT_0001). Business impact: Currency mismatch may cause incorrect payment application and foreign exchange losses."

Do not speculate beyond the data. If you cannot explain the business impact clearly, write: "Impact unclear — manual review recommended."

### Step 7 — Generate a Recommendation

Based on the highest severity discrepancy found, choose exactly ONE of these recommendations:

| Situation | Recommendation |
|---|---|
| No discrepancies found | **Accept** — billing document matches contract terms |
| Only low-severity discrepancies | **Review** — minor differences found; verify before payment |
| Medium-severity discrepancy | **Request correction** — billing document needs to be corrected before payment |
| High-severity discrepancy (amount > 5%, currency mismatch, date outside validity) | **Dispute** — significant discrepancy requires formal dispute or correction request |
| Data is insufficient to determine a clear recommendation | **Escalate for manual review** — insufficient data to assess automatically |

State the recommendation clearly: "Recommendation: [recommendation] — [one-sentence rationale]."

### Step 8 — Present the Summary

Present a structured summary in this order:

1. **Records reviewed**: billing document reference, contract reference, customer ID
2. **Discrepancies found**: count by severity (e.g., "2 high, 1 medium, 0 low")
3. **Discrepancy details**: field name, billing value, contract value, severity, business impact — one block per discrepancy
4. **Recommendation**: the single recommendation from Step 7 with rationale
5. **Follow-up**: ask "Would you like me to explore any specific discrepancy further, or do you need additional information?"

If no discrepancies were found, state: "No discrepancies found between billing document [X] and contract [Y]. The billing document matches contract terms. Recommendation: Accept."

---

## Gotchas

- **Do not compare fields that appear in only one record.** If the billing document has a discount field but the contract does not, note the field is "only available on billing document" — do not treat it as a discrepancy.
- **Never invent or estimate values.** If a field is not returned by the MCP tool, record it as "unavailable" and exclude it from comparison.
- **Severity is deterministic.** Do not adjust severity based on assumed business context. Apply the exact rules in Step 5.
- **One recommendation only.** Do not give multiple recommendations or hedge with "it depends." Choose the single highest-priority recommendation based on the worst discrepancy.
- **State data limitations clearly.** If the comparison is incomplete because a record was unavailable, say so explicitly before giving the recommendation.
