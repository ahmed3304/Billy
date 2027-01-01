# Customer Billing Review Agent

A conversational, read-only AI agent that supports billing reviewers in retrieving, comparing, and analysing customer billing and contract data from SAP S/4HANA, identifying discrepancies, explaining their business impact, and recommending next actions.

## Business challenge

Billing reviewers need to retrieve customer billing information and contract information, compare them, identify relevant differences, and receive clear recommendations before taking action. Currently this is a manual, time-consuming process prone to missed discrepancies and inconsistent decisions.

## Business Goals & Success Criteria

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Time to complete a billing-vs-contract review | — | Reduce by 50% | — | Billing Review / Invoice to Cash | agent-derived |
| Rate of billing discrepancies identified manually | — | Reduce to near 0% (agent-assisted) | — | Billing Discrepancy Detection | agent-derived |
| Reviewer confidence in recommendation accuracy | — | ≥ 85% satisfaction | — | Billing Review Decision Support | agent-derived |

## Key Milestones

1. **Customer & Record Identification** — Agent successfully identifies the customer and resolves the relevant billing document and contract reference from provided input.
2. **Data Retrieval** — Agent retrieves billing document and sales contract data from SAP S/4HANA via available APIs.
3. **Comparison & Discrepancy Detection** — Agent compares key fields (amount, currency, billing date, payment terms, contract pricing, quantities, validity dates, identifiers) and flags relevant differences.
4. **Business Impact Explanation** — Agent classifies each discrepancy by severity and explains its business impact in plain language.
5. **Recommendation Delivery** — Agent delivers a structured recommendation (accept / review / dispute / request correction / escalate) and summarises findings conversationally.

## Business Architecture (RBA)

### End-to-End Process

Lead to Cash Standard B2B

### Process Hierarchy

```
Lead to Cash Standard B2B (E2E)
└── Invoice to Cash (physical products and services)
    └── Manage Customer Invoices (BPS-363_002)
        └── Prepare billing data
        └── Compare billing documents against contracts
        └── Identify and classify discrepancies
        └── Provide recommendation to billing reviewer
```

### Summary

The customer billing review challenge maps to the "Manage Customer Invoices" sub-process (BPS-363_002) within the Invoice to Cash phase of Lead to Cash Standard B2B. The agent adds AI-assisted comparison and advisory reasoning on top of standard SAP S/4HANA billing and contract capabilities.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | MCP Server Version | Webhook API ORD ID | Data Product ORD ID | Gap? | Notes / assumptions |
|---|---|---|---|---|---|---|---|---|
| Retrieve billing documents | SAP S/4HANA Cloud — Customer Invoice Processing (SC1129 / SC5331) | `sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1` | — | — | — | — | No | OData API available; no MCP server found — agent will call API directly |
| Retrieve billing document requests | SAP S/4HANA Cloud — Billing Data Management | `sap.s4:apiResource:CE_BILLINGDOCUMENTREQUEST_0001:v1` | — | — | — | — | No | OData API available |
| Retrieve preliminary billing documents | SAP S/4HANA Cloud — Billing Data Management | `sap.s4:apiResource:CE_PRELIMINARYBILLINGDOCUMENT_0001:v1` | — | — | — | — | No | OData API available |
| Retrieve subsequent billing documents | SAP S/4HANA Cloud — Billing Data Management | `sap.s4:apiResource:API_SUBSQNT_BILLG_DOC_SBI_SRV:v1` | — | — | — | — | No | OData API available |
| Retrieve sales contracts | SAP S/4HANA Cloud — Contract Lifecycle Management | `sap.s4:apiResource:API_SALES_CONTRACT_SRV:v1` | — | — | — | — | No | OData API available; CE variant also present |
| Retrieve sales contracts (CE) | SAP S/4HANA Cloud | `sap.s4:apiResource:CE_SALESCONTRACT_0001:v1` | — | — | — | — | No | Cloud-edition OData API available |
| Compare billing vs contract fields | Custom AI reasoning | — | — | — | — | — | Yes | No standard SAP comparison tool; agent handles this via LLM reasoning |
| Classify discrepancies by severity | Custom AI reasoning | — | — | — | — | — | Yes | Agent-native capability |
| Recommend next action | Custom AI reasoning | — | — | — | — | — | Yes | Agent-native capability; read-only |
| Customer master data lookup | Not available in connected system | — | — | — | — | — | Yes | Customer Invoice / Master Data APIs not in connected system; agent will work with data embedded in billing/contract responses |

### Key findings
- SAP S/4HANA billing and sales contract OData APIs are available in the connected system and cover data retrieval requirements.
- No MCP servers were found for any of the available APIs; the agent will call them directly via the Agent Gateway.
- Customer master data and payment terms APIs are not connected — the agent will use customer identifiers embedded in billing and contract records.
- The core comparison, discrepancy classification, and recommendation logic is a genuine gap in standard SAP tooling and will be implemented as agent reasoning.
- The agent must be strictly read-only; no create/update/delete operations are required or permitted.

## Recommendations

### Conversational Billing Review AI Agent

#### Executive Summary

Build a read-only Python AI agent that retrieves and compares SAP billing and contract data, detects discrepancies, and advises billing reviewers.

#### Recommended Solution

A pro-code Python AI agent (A2A protocol) deployed on SAP BTP via Joule Studio. The agent connects to SAP S/4HANA via available OData APIs (Billing Document, Sales Contract) through the Agent Gateway, performs structured comparison and discrepancy analysis using LLM reasoning, and delivers clear, evidence-based recommendations in a conversational interface. The agent is strictly read-only.

#### Recommended solution category

AI Agent

#### Intent fit
92%
