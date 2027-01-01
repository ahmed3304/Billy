# Specification: customer-billing-review-agent

> **Guidelines**: Read all applicable guidelines before executing ANY tasks below:
> - [guidelines.md](../guidelines.md) — Universal execution rules
> - [guidelines-agent.md](../guidelines-agent.md) — Universal agent patterns
> - [guidelines-agent-python.md](../guidelines-agent-python.md) — Python implementation details
> - [guidelines-agent-skills.md](../guidelines-agent-skills.md) — Runtime skills patterns
> - [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) — MCP integration patterns

---

## Basic Setup

- [x] Read `product-requirements-document.md` and `intent.md` for full context before starting implementation.
- [x] Bootstrap agent code in `assets/customer-billing-review-agent/` using instructions from the sap-agent-bootstrap section. (invoke from inside `assets/customer-billing-review-agent/`, use copy commands — do NOT create files manually)
- [x] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`

---

## Runtime Skills

- [x] Create a runtime skill at `assets/customer-billing-review-agent/app/skills/billing-review/SKILL.md` with the following content:
  - **name**: `billing-review`
  - **description**: Step-by-step instructions for comparing a billing document against a sales contract, classifying discrepancies, and generating a recommendation.
  - **Body** must include:
    1. Identify the customer, billing document, and contract from user input. Ask for clarification if ambiguous.
    2. Retrieve billing document data using the Billing Document MCP tool. State clearly if not found.
    3. Retrieve sales contract data using the Sales Contract MCP tool. State clearly if not found.
    4. Compare the following fields (use only fields present in both records):
       - Invoice amount vs contract price
       - Currency
       - Billing date vs contract validity/billing period
       - Payment terms
       - Quantities
       - Discounts
       - Customer identifiers
       - Contract identifiers
    5. For each differing field: record the field name, billing document value, contract value, and source record.
    6. Classify each discrepancy as high / medium / low severity. Use these rules:
       - High: financial amount difference > 5%, or currency mismatch, or billing outside validity period.
       - Medium: payment terms differ, or quantity mismatch within 5–15%.
       - Low: identifier discrepancies, minor date shifts within grace period.
    7. Explain each discrepancy in plain business language (no technical jargon).
    8. Choose ONE recommendation: accept / review / dispute / request correction / escalate for manual review. Base it on the highest severity discrepancy found.
    9. Present a concise summary: number of discrepancies, highest severity, recommendation.
    10. Ask whether the reviewer needs clarification or wishes to explore a specific discrepancy further.

---

## Project-Specific Tasks

### Agent Identity and System Prompt

- [x] In `assets/customer-billing-review-agent/app/agent.py`, set the agent name and description:
  - Name: `Customer Billing Review Agent`
  - Description: `Conversational read-only agent that retrieves SAP S/4HANA billing documents and sales contracts, compares them field by field, identifies discrepancies, explains their business impact, and recommends a next action (accept, review, dispute, request correction, or escalate).`
- [x] In the `@prompt_section` / `get_system_prompt` function, include the following instructions:
  - You are a read-only billing review assistant. You help billing reviewers compare billing documents against sales contracts in SAP S/4HANA.
  - Always ask for the minimum information needed: a customer identifier AND either a billing document number or a contract reference.
  - Retrieve data only through the MCP tools available to you. Never fabricate, assume, or estimate field values.
  - Use the `billing-review` runtime skill for step-by-step comparison logic.
  - Compare only fields available in both records. Clearly state when a field is unavailable.
  - Classify discrepancies as high, medium, or low severity.
  - Explain each difference in plain English and reference the source record and field name.
  - Provide exactly one recommendation per review: accept / review / dispute / request correction / escalate for manual review.
  - If data is ambiguous or incomplete, ask for clarification or recommend manual review.
  - Never create, update, delete, or post any SAP data. All operations are strictly read-only.
  - Do not expose unnecessary personal or sensitive data.
  - Respond in English.

### Customer and Record Identification (REQ-01)

- [x] Implement conversation logic to elicit at minimum: customer identifier (customer ID, name, or billing partner) AND one of (billing document number, invoice number, contract reference).
- [x] If user provides only partial information, ask targeted follow-up questions before retrieving data.
- [x] If multiple records match, present a concise disambiguation list and ask the user to confirm which record to use.

### Billing Document Retrieval (REQ-02)

- [x] Use the Billing Document MCP tool (generated from `CE_BILLINGDOCUMENT_0001`) to retrieve billing documents. Supported read operations:
  - List/filter billing documents by customer ID, billing document number, or billing date range.
  - Read individual billing document details including: invoice amount, currency, billing date, payment terms, quantities, customer ID, and related contract references.
- [x] If the billing document is not found, inform the user explicitly and ask for an alternative reference.
- [x] Also use Billing Document Request MCP tool (`CE_BILLINGDOCUMENTREQUEST_0001`) when the user provides a billing document request reference.
- [x] Use Preliminary Billing Document MCP tool (`CE_PRELIMINARYBILLINGDOCUMENT_0001`) when the user requests a preliminary billing review.
- [x] Use Subsequent Billing Document MCP tool (`API_SUBSQNT_BILLG_DOC_SBI_SRV`) when the user requests subsequent billing document data.

### Sales Contract Retrieval (REQ-02)

- [x] Use the Sales Contract MCP tool (generated from `CE_SALESCONTRACT_0001`) to retrieve contract data. Supported read operations:
  - List/filter contracts by customer ID, contract number, or validity date range.
  - Read individual contract details including: contract pricing, discounts, billing period, validity dates, payment terms, quantities, customer identifiers, and contract identifiers.
- [x] Also use `API_SALES_CONTRACT_SRV` MCP tool for additional contract fields if `CE_SALESCONTRACT_0001` does not return sufficient detail.
- [x] If the contract is not found, inform the user explicitly and ask for clarification.

### Field-Level Comparison (REQ-03)

- [x] Apply comparison logic from the `billing-review` runtime skill.
- [x] Compare the following fields (only when present in both records):
  - Invoice amount vs contract price
  - Currency
  - Billing date vs contract billing period / validity dates
  - Payment terms
  - Quantities / line-item quantities
  - Discounts
  - Customer identifiers
  - Contract identifiers
- [x] Report only fields with relevant differences. Do not list matching fields.
- [x] For each differing field, include: field name, billing document value, contract value, and the ORD ID / API of the source record.

### Discrepancy Classification and Business Impact (REQ-04)

- [x] Classify each discrepancy as high / medium / low severity using the rules defined in the `billing-review` runtime skill.
- [x] Provide a plain-language business impact explanation for each discrepancy (e.g., "Invoice amount exceeds contract price by 12%, which may result in a disputed payment or delayed settlement.").
- [x] Reference the source record and field for every explained discrepancy.

### Recommendation Delivery (REQ-05)

- [x] Deliver one recommendation per review session: accept / review / dispute / request correction / escalate for manual review.
- [x] Ground the recommendation in the retrieved records — do not speculate.
- [x] Provide a concise summary: number of discrepancies found, highest severity level, and the recommendation.
- [x] Ask a follow-up question if required data was missing or if the reviewer wants to examine a specific discrepancy further.

### Read-Only Enforcement (REQ-06)

- [x] Ensure no MCP tool or API call uses HTTP methods POST, PUT, PATCH, or DELETE.
- [x] In the system prompt, explicitly instruct the agent that all operations are read-only.
- [x] In the `mcp-translation-file` scope (see MCP Tool Integration below), set `MCP tool scope: read-only` for all APIs.

---

## MCP API Scope

```
MCP API: sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1
MCP tool scope: read-only
Resources in scope: BillingDocument, BillingDocumentItem, BillingDocumentItemPartner, BillingDocumentItemPricingElement
```

```
MCP API: sap.s4:apiResource:CE_BILLINGDOCUMENTREQUEST_0001:v1
MCP tool scope: read-only
Resources in scope: BillingDocumentRequest, BillingDocumentRequestItem
```

```
MCP API: sap.s4:apiResource:CE_PRELIMINARYBILLINGDOCUMENT_0001:v1
MCP tool scope: read-only
Resources in scope: PreliminaryBillingDocument, PreliminaryBillingDocumentItem
```

```
MCP API: sap.s4:apiResource:API_SUBSQNT_BILLG_DOC_SBI_SRV:v1
MCP tool scope: read-only
Resources in scope: all
```

```
MCP API: sap.s4:apiResource:CE_SALESCONTRACT_0001:v1
MCP tool scope: read-only
Resources in scope: SalesContract, SalesContractItem, SalesContractItemPricingElement
```

```
MCP API: sap.s4:apiResource:API_SALES_CONTRACT_SRV:v1
MCP tool scope: read-only
Resources in scope: A_SalesContract, A_SalesContractItem, A_SalesContractItemPricingElement
```

---

## Business Instrumentation

- [x] Instrument all 5 PRD milestones using `instrumentation.log_milestone` and a named OpenTelemetry span around each business operation:

  | Milestone | Log on achievement | Log on miss |
  |---|---|---|
  | M1: Customer & Record Identification | `M1.achieved: customer and record identification completed — customer_id={customer_id}, billing_doc={billing_doc}, contract_ref={contract_ref}` | `M1.missed: could not resolve customer or record — insufficient or ambiguous input provided` |
  | M2: Data Retrieval | `M2.achieved: billing and contract data retrieved — billing_doc={billing_doc}, contract_ref={contract_ref}` | `M2.missed: data retrieval failed or returned no results — billing_doc={billing_doc}, contract_ref={contract_ref}` |
  | M3: Comparison & Discrepancy Detection | `M3.achieved: comparison complete — {n} discrepancies identified` | `M3.missed: comparison could not be completed — insufficient data for one or both records` |
  | M4: Business Impact Explanation | `M4.achieved: discrepancies classified and explained — high={high}, medium={medium}, low={low}` | `M4.missed: could not classify or explain discrepancies — data insufficient` |
  | M5: Recommendation Delivery | `M5.achieved: recommendation delivered — action={recommendation}` | `M5.missed: recommendation could not be generated — ambiguous or incomplete data` |

- [x] Verify `bootstrap(app)` is called after `app = server.build()` in `main.py`

---

## MCP Tool Integration

> Read [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) for complete MCP integration patterns.

- [x] Verify `api-specs/` contains all 6 downloaded EDMX files:
  - `CE_BILLINGDOCUMENT_0001.edmx`
  - `CE_BILLINGDOCUMENTREQUEST_0001.edmx`
  - `CE_PRELIMINARYBILLINGDOCUMENT_0001.edmx`
  - `API_SUBSQNT_BILLG_DOC_SBI_SRV.edmx`
  - `CE_SALESCONTRACT_0001.edmx`
  - `API_SALES_CONTRACT_SRV.edmx`
- [x] Invoke `mcp-translation-file` skill for each EDMX file above, using the MCP API scope blocks defined in this spec to restrict tool generation to read-only operations and required resources only.
- [x] Invoke `setup-solution` to register all generated MCP server assets in `solution.yaml` and create their `asset.yaml` files.
- [x] Verify the agent's `AgentExecutor` loads tools via `mcp_providers.agw.get_mcp_tools()` — do not add a second MCP loader or direct HTTP clients.
- [x] Add all generated MCP server ORD IDs to `asset.yaml` under `requires` — one entry per MCP server.
- [x] Generate `mcp-mock.json` using the `mcp-mock-config` skill (required before tests can run).

---

## Testing

- [x] `conftest.py` sets only `IBD_TESTING=true` — agent runs with mock MCP results during tests.
- [x] Write one integration test that:
  - Calls the agent's `invoke` function with a sample customer ID, billing document number, and contract reference.
  - Mocks LLM responses and all MCP tool responses.
  - Asserts the agent returns a response containing at least: a comparison summary, at least one discrepancy (or an explicit "no discrepancies found"), and a recommendation.
- [x] Run `pytest` from `assets/customer-billing-review-agent/` (no args). If coverage < 70%, add tests until threshold met.
- [x] Run `pytest` again from `assets/customer-billing-review-agent/` to generate final `test_report.json`.
- [x] Verify `test_report.json` exists in `assets/customer-billing-review-agent/`.
