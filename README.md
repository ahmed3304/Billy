# Billy-BOB

An **Agent** and an **Agent Extension** for SAP finance teams, both read-only. Each lives in its own folder with its own solution manifest and requirements.

| Section | Name | Purpose |
|---|---|---|
| [Agent](#agent) | Customer Billing Review Agent | Compares billing documents against sales contracts |
| [Agent Extension](#agent-extension) | Financial Closing Escalation Extension | Prioritizes and routes financial closing issues |

```
.
├── customer-billing-review-agent/
│   ├── solution.yaml
│   ├── product-requirements-document.md
│   ├── specification/
│   └── assets/          # Agent code and MCP server definitions
└── financial-closing-escalation-extension/
    ├── solution.yaml
    ├── product-requirements-document.md
    ├── TEST-REPORT.md
    ├── specification/
    └── assets/          # Agent extension definition and evaluation scenarios
```

## Agent

**Customer Billing Review Agent**

A read-only conversational AI agent that compares SAP S/4HANA billing documents against sales contracts. It flags discrepancies, explains their business impact and recommends a next action. The reviewer makes the final decision.

### What it does

1. Asks for a customer identifier plus a billing document number or contract reference.
2. Retrieves the records through MCP tools exposed by SAP Agent Gateway.
3. Compares amounts, currency, billing date against contract validity, payment terms, quantities, discounts and identifiers.
4. Classifies each discrepancy as high, medium or low severity.
5. Returns one recommendation: **accept**, **review**, **request correction**, **dispute** or **escalate for manual review**.

Example prompt:

```
Compare billing document 9000001234 against contract 4000005678 for customer C1001
```

### Architecture

#### Components

```mermaid
flowchart TB
    U["Reviewer / A2A client"] -->|"JSON-RPC"| SRV

    subgraph AGENT["Agent: Billing Review (port 5000)"]
        SRV["A2A server and JWT identity"] --> EXE["Agent executor"]
        EXE --> CORE["LangGraph agent"]
        CORE <--> MEM[("Memory, 1 h TTL")]
        CORE --> SUM["Summarizer<br/>over 100k tokens"]
        CORE --> OBS["Tracing and milestones"]
        CORE --> GUARD["Prompt injection scanner"]
        GUARD --> LOCAL["Date/time and<br/>skill loader"]
        GUARD --> MCP["MCP tool provider"]
    end

    CORE -->|"LiteLLM"| AICORE["SAP Generative AI Hub"]
    SUM --> AICORE
    MCP -.->|"local mode"| MOCK[("mcp-mock.json")]
    MCP -->|"production"| AGW["SAP Agent Gateway"]
    AGW --> SERVERS["6 MCP servers"]
    SERVERS --> S4["SAP S/4HANA Cloud"]
```

#### Request flow

```mermaid
sequenceDiagram
    actor R as Reviewer
    participant A as Agent
    participant M as LLM
    participant T as MCP tools
    participant S as S/4HANA

    R->>A: Review request
    A->>T: Discover tools for this user
    A->>M: Prompt, history and tool list
    M->>A: Load billing-review skill
    alt Information missing
        A-->>R: Ask a clarifying question
    else Enough information
        M->>A: Request billing document and contract
        A->>T: Call read tools
        T->>S: OData read
        S-->>T: Records
        T-->>A: Tool results
        A->>A: Scan results for prompt injection
        A->>M: Scanned results
        M-->>A: Comparison, severity and recommendation
        A-->>R: Review summary
    end
```

Built with Python, [A2A](https://a2a-protocol.org), LangChain / LangGraph, LiteLLM and SAP Cloud SDK. The default model is `sap/anthropic--claude-4.6-sonnet`, with `sap/anthropic--claude-4.5-haiku` used to summarize long conversations.

#### SAP APIs

| MCP server asset | OData API |
|---|---|
| `sap-s4-ce-billingdocument-0001-mcp-server` | `CE_BILLINGDOCUMENT_0001` |
| `sap-s4-ce-billingdocumentrequest-0001-mcp-server` | `CE_BILLINGDOCUMENTREQUEST_0001` |
| `sap-s4-ce-preliminarybillingdocument-mcp-server` | `CE_PRELIMINARYBILLINGDOCUMENT_0001` |
| `sap-s4-ce-salescontract-0001-mcp-server` | `CE_SALESCONTRACT_0001` |
| `sap-s4-sales-contract-srv-mcp-server` | `API_SALES_CONTRACT_SRV` |
| `sap-s4-subsqnt-billg-doc-sbi-mcp-server` | `API_SUBSQNT_BILLG_DOC_SBI_SRV` |

### Getting started

#### Prerequisites

- Python 3.11 or later
- SAP AI Core credentials with access to the models above

Local mode mocks the SAP data, but the language model calls are real, so AI Core credentials are still needed.

#### Install

```bash
cd customer-billing-review-agent/assets/customer-billing-review-agent
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r requirements-test.txt
```

#### Run locally

```bash
export IBD_TESTING=1   # use mcp-mock.json instead of live SAP systems

export AICORE_CLIENT_ID="..."
export AICORE_CLIENT_SECRET="..."
export AICORE_AUTH_URL="https://..."
export AICORE_BASE_URL="https://..."

python app/main.py
```

The server listens on `http://localhost:5000`.

#### Send a request

```bash
curl -s -X POST http://localhost:5000/ \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": "1",
    "method": "message/send",
    "params": {
      "message": {
        "role": "user",
        "kind": "message",
        "messageId": "msg-01",
        "parts": [{"kind": "text", "text": "Compare billing document 9000001234 against contract 4000005678 for customer C1001"}]
      }
    }
  }'
```

To continue the conversation, add the returned `contextId` to the next message.

### Configuration

| Variable | Default | Description |
|---|---|---|
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `5000` | Server port |
| `AGENT_PUBLIC_URL` | built from host and port | URL advertised in the agent card |
| `IBD_TESTING` | unset | Set to `1` to use mock tools. Never set this in production |
| `PROMPT_INJECTION_DETECTION` | `true` | Scan tool results for prompt injection |
| `PROMPT_INJECTION_MODE` | `block` | `block` sanitizes, `log` only warns |
| `PROMPT_INJECTION_LLM_ENABLED` | `false` | Add LLM-based detection (more latency and cost) |
| `PROMPT_INJECTION_LLM_MODEL` | `sap/anthropic--claude-4.5-haiku` | Model used for that detection |
| `AGENT_INJECTION_RESISTANCE` | empty | Extra domain-specific instructions against injection |

### Severity rules

| Severity | Examples |
|---|---|
| High | Amount differs by more than 5%, currency mismatch, billing date outside contract validity |
| Medium | Payment terms or discount rate differ, quantity differs by 5–15% |
| Low | Identifier format differences, minor date shifts within the grace period |

The full logic is in [`SKILL.md`](customer-billing-review-agent/assets/customer-billing-review-agent/app/skills/billing-review/SKILL.md).

### Testing

From `customer-billing-review-agent/assets/customer-billing-review-agent`:

```bash
pytest
```

Tests run with `IBD_TESTING=1` and write coverage to `coverage.json`.

### Safety and limitations

- The agent is designed to be read-only and is instructed never to create, update, delete or post SAP data. Enforce this with read-only permissions on the SAP side as well.
- Comparison and severity classification are performed by the language model, so verify results before acting on them.
- Milestone logs (`M1`–`M5`) are inferred from keywords in the response text and are only approximate.

## Agent Extension

**Financial Closing Escalation Extension**

An agent extension for the SAP Financial Closing Assistant that classifies closing issues as **Critical**, **High**, **Medium** or **Low**, names an escalation owner and team, recommends a next action and deadline, and explains which rule was triggered. It contains no application code: all behavior is defined as instructions in [`extension.yaml`](financial-closing-escalation-extension/assets/financial-closing-escalation-extension/extension.yaml).

It covers open reconciliations, unmatched transactions, failed closing jobs, missing approvals, open postings, overdue tasks and high-value variances. It asks for missing details before classifying, and can produce a prioritized summary of all issues discussed.

### Architecture

#### Components

```mermaid
flowchart LR
    U["Controller / closing manager"]

    subgraph BASE["SAP Financial Closing Assistant (base agent)"]
        CORE["Core behavior<br/>and data context"]
        subgraph EXT["Agent extension: Escalation (instructions only)"]
            TH["Configurable thresholds"]
            RULES["Priority rules"]
            MATRIX["Escalation matrix and paths"]
            FORMAT["Response format"]
            CONS["Read-only constraints"]
        end
    end

    U <--> CORE
    TH --> RULES --> MATRIX --> FORMAT
    CONS -.-> FORMAT
    EXT -.->|"augments, does not override"| CORE
```

#### Decision flow

```mermaid
flowchart TB
    A["Closing issue"] --> B{"Details known?"}
    B -->|"No"| C["Ask a question"]
    C --> A
    B -->|"Yes"| D["Apply the highest matching level"]
    D --> P1["Critical"] & P2["High"] & P3["Medium"] & P4["Low"]
    P1 & P2 & P3 & P4 --> G["Look up owner and team"]
    G --> H["Response: priority, escalation path,<br/>owner, action, deadline, reason"]
```

### Requirements

The base agent `sap.agtcloass:agent:financial-closing-assistant:v1` (v1.0.0) must be available in your environment. It is not included in this repository.

### Priority rules

The highest matching level applies.

| Priority | Any of these |
|---|---|
| Critical | Amount over $100,000; 1 day or less to close; failed closing job with audit or legal impact; missing approval on a period-end entry over $100,000 |
| High | Amount $50,000 to $100,000; 2 days or less to close; 2 or more repeated failures; reconciliation open more than 3 business days |
| Medium | Amount $10,000 to $50,000; 4 days or less to close; a single failed job with no audit or legal impact |
| Low | None of the above |

### Before go-live

Thresholds, owners and teams in `extension.yaml` are placeholders. Replace them with your company's values and confirm how thresholds apply across currencies.

### Testing

Evaluation scenarios are in [`aeval/`](financial-closing-escalation-extension/assets/financial-closing-escalation-extension/aeval). [`TEST-REPORT.md`](financial-closing-escalation-extension/TEST-REPORT.md) records four manual test cases, all passing, and structural validation of eight automated scenarios.
