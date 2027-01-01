"""Integration tests for the Customer Billing Review Agent."""

import asyncio
import json
import os
import sys
import types
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_mock_tool(name: str, description: str = "mock tool") -> StructuredTool:
    """Return a StructuredTool with a no-op coroutine."""

    async def _noop(**kwargs):
        return {"mock": True, "tool": name}

    return StructuredTool.from_function(
        coroutine=_noop,
        name=name,
        description=description,
    )


BILLING_TOOL = make_mock_tool(
    "list_billingdocument_for_sap_self",
    "List billing documents",
)
CONTRACT_TOOL = make_mock_tool(
    "list_salescontract_for_sap_self",
    "List sales contracts",
)
MOCK_TOOLS = [BILLING_TOOL, CONTRACT_TOOL]


# ---------------------------------------------------------------------------
# LLM mock helpers
# ---------------------------------------------------------------------------

def _make_llm_mock(response_text: str) -> MagicMock:
    """Build a ChatLiteLLM-compatible mock that returns response_text."""
    llm_mock = MagicMock()

    # Mock the bind_tools method (called by create_agent)
    bound_mock = MagicMock()
    llm_mock.bind_tools.return_value = bound_mock

    # The bound model's ainvoke returns an AIMessage
    async def _ainvoke(messages, **kwargs):
        return AIMessage(content=response_text)

    bound_mock.ainvoke = AsyncMock(side_effect=_ainvoke)

    return llm_mock


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

class TestBillingReviewAgentBasic:
    """Basic agent structure and initialization tests."""

    def test_agent_imports(self):
        """Agent module should import without errors."""
        import agent as ag
        assert hasattr(ag, "SampleAgent")
        assert hasattr(ag, "get_system_prompt")
        assert hasattr(ag, "AgentResponse")

    def test_system_prompt_contains_required_content(self):
        """System prompt must include key billing review instructions."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "read-only" in prompt.lower()
        assert "billing" in prompt.lower()
        assert "contract" in prompt.lower()
        assert "recommendation" in prompt.lower() or "recommend" in prompt.lower()
        assert "fabricate" in prompt.lower() or "invent" in prompt.lower()

    def test_agent_response_dataclass(self):
        """AgentResponse should have the expected fields."""
        import agent as ag
        resp = ag.AgentResponse(status="completed", message="test")
        assert resp.status == "completed"
        assert resp.message == "test"

    def test_sample_agent_init(self):
        """SampleAgent should initialize without raising."""
        import agent as ag
        a = ag.SampleAgent()
        assert a is not None

    def test_supported_content_types(self):
        """Agent must declare supported content types."""
        import agent as ag
        assert "text" in ag.SampleAgent.SUPPORTED_CONTENT_TYPES


class TestBillingReviewSystemPrompt:
    """Tests for system prompt correctness."""

    def test_prompt_mentions_severity_classification(self):
        """Prompt should include severity classification rules."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "high" in prompt.lower()
        assert "medium" in prompt.lower()
        assert "low" in prompt.lower()

    def test_prompt_mentions_recommendation_options(self):
        """Prompt should enumerate recommendation options."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "accept" in prompt.lower() or "dispute" in prompt.lower()

    def test_prompt_mentions_billing_review_skill(self):
        """Prompt should instruct agent to use the billing-review skill."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "billing-review" in prompt.lower() or "billing review" in prompt.lower()

    def test_prompt_enforces_no_write_operations(self):
        """Prompt must explicitly prohibit write operations."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "read-only" in prompt.lower()

    def test_defensive_suffix_present(self):
        """Prompt should contain injection-resistance instructions."""
        import agent as ag
        prompt = ag.get_system_prompt()
        assert "tool results" in prompt.lower() or "security" in prompt.lower()


class TestBillingReviewSkillFile:
    """Tests that the billing-review runtime skill exists and has required content."""

    @pytest.fixture
    def skill_path(self):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base, "app", "skills", "billing-review", "SKILL.md")

    def test_skill_file_exists(self, skill_path):
        assert os.path.isfile(skill_path), f"SKILL.md not found at {skill_path}"

    def test_skill_has_required_sections(self, skill_path):
        content = open(skill_path).read()
        assert "retrieve" in content.lower()
        assert "comparison" in content.lower() or "compare" in content.lower()
        assert "recommendation" in content.lower()
        assert "severity" in content.lower()

    def test_skill_frontmatter_present(self, skill_path):
        content = open(skill_path).read()
        assert content.startswith("---"), "SKILL.md must start with YAML frontmatter"
        assert "name:" in content
        assert "description:" in content


class TestMilestoneInstrumentation:
    """Tests for PRD milestone instrumentation in agent.py."""

    def test_milestone_logging_function_imported(self):
        import agent as ag
        # log_milestone must be importable from instrumentation module
        from instrumentation import log_milestone
        assert callable(log_milestone)

    def test_instrument_milestones_method_exists(self):
        import agent as ag
        agent = ag.SampleAgent()
        assert hasattr(agent, "_instrument_milestones"), \
            "SampleAgent must have _instrument_milestones method"

    def test_milestone_m5_achieved_on_recommendation(self):
        """M5 should be achieved when response contains 'Recommendation:'."""
        import agent as ag
        from unittest.mock import patch as mock_patch
        agent_inst = ag.SampleAgent()
        calls = []

        with mock_patch("agent.log_milestone", side_effect=lambda mid, ach, desc: calls.append((mid, ach))):
            agent_inst._instrument_milestones(
                query="Compare billing document 9000001234 against contract 4000005678",
                response="Recommendation: Dispute — invoice amount exceeds contract price by 13.6%."
            )

        m5_calls = [c for c in calls if c[0] == "M5"]
        assert any(c[1] for c in m5_calls), "M5 should be achieved when recommendation is present"

    def test_milestone_m3_achieved_on_discrepancy(self):
        """M3 should be achieved when response mentions discrepancies."""
        import agent as ag
        from unittest.mock import patch as mock_patch
        agent_inst = ag.SampleAgent()
        calls = []

        with mock_patch("agent.log_milestone", side_effect=lambda mid, ach, desc: calls.append((mid, ach))):
            agent_inst._instrument_milestones(
                query="Compare billing 9000001234 vs contract 4000005678 for customer C1001",
                response="I found 2 discrepancies: invoice amount mismatch and currency difference."
            )

        m3_calls = [c for c in calls if c[0] == "M3"]
        assert any(c[1] for c in m3_calls), "M3 should be achieved when discrepancies are mentioned"


class TestBillingReviewIntegration:
    """End-to-end integration test of the agent flow."""

    @pytest.mark.asyncio
    async def test_agent_invoke_returns_completed_response(self):
        """Agent.invoke should return a completed response for a billing review query."""
        import agent as ag

        comparison_response = (
            "I have compared billing document 9000001234 against contract 4000005678 "
            "for customer C1001.\n\n"
            "**Discrepancies found: 1 high, 0 medium, 0 low**\n\n"
            "1. Invoice amount (High severity): Billing document shows EUR 12,500.00 "
            "(CE_BILLINGDOCUMENT_0001), contract shows EUR 11,000.00 (CE_SALESCONTRACT_0001). "
            "Business impact: Invoice exceeds contracted price by 13.6%, which may result in "
            "a payment dispute.\n\n"
            "**Recommendation: Dispute** — invoice amount exceeds contracted price by more than 5%."
        )

        agent_inst = ag.SampleAgent()

        with patch.object(agent_inst, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Compare billing 9000001234 vs contract 4000005678"),
                    AIMessage(content=comparison_response),
                ]
            }

            result = await agent_inst.invoke(
                query="Compare billing document 9000001234 against contract 4000005678 for customer C1001",
                context_id="test-context-001",
                tools=MOCK_TOOLS,
            )

        assert result.status == "completed"
        assert "discrepanc" in result.message.lower() or "dispute" in result.message.lower()

    @pytest.mark.asyncio
    async def test_agent_asks_for_missing_info(self):
        """Agent should ask for clarification when customer ID is missing."""
        import agent as ag

        clarification_response = (
            "To compare your billing document, I need both a customer identifier and "
            "a contract reference. Could you please provide the customer ID?"
        )

        agent_inst = ag.SampleAgent()

        with patch.object(agent_inst, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Compare billing 9000001234"),
                    AIMessage(content=clarification_response),
                ]
            }

            result = await agent_inst.invoke(
                query="Compare billing document 9000001234",
                context_id="test-context-002",
                tools=MOCK_TOOLS,
            )

        assert result.status == "completed"
        # Response should be asking for more info
        assert (
            "provide" in result.message.lower()
            or "customer" in result.message.lower()
            or "contract" in result.message.lower()
        )

    @pytest.mark.asyncio
    async def test_agent_handles_no_tools_gracefully(self):
        """Agent should respond gracefully when no tools are available."""
        import agent as ag

        agent_inst = ag.SampleAgent()

        no_tools_response = "Tools are temporarily unavailable. Please try again."

        with patch.object(agent_inst, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Compare billing"),
                    AIMessage(content=no_tools_response),
                ]
            }

            result = await agent_inst.invoke(
                query="Compare billing",
                context_id="test-context-003",
                tools=[],
            )

        assert result.status == "completed"
        assert result.message  # non-empty response

    @pytest.mark.asyncio
    async def test_agent_stream_yields_processing_then_complete(self):
        """Agent.stream should yield a 'Processing' chunk then a final complete chunk."""
        import agent as ag

        final_response = "No discrepancies found. Recommendation: Accept."
        agent_inst = ag.SampleAgent()

        with patch.object(agent_inst, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Review billing 9000001234 vs contract 4000005678"),
                    AIMessage(content=final_response),
                ]
            }

            chunks = []
            async for chunk in agent_inst.stream(
                query="Review billing 9000001234 vs contract 4000005678",
                context_id="test-context-004",
                tools=MOCK_TOOLS,
            ):
                chunks.append(chunk)

        assert len(chunks) >= 2
        assert not chunks[0]["is_task_complete"]  # first: processing
        assert chunks[-1]["is_task_complete"]  # last: complete
        assert "discrepanc" in chunks[-1]["content"].lower() or "recommendation" in chunks[-1]["content"].lower()


class TestMcpMockConfig:
    """Tests for mcp-mock.json validity."""

    @pytest.fixture
    def mock_path(self):
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(base, "mcp-mock.json")

    def test_mcp_mock_exists(self, mock_path):
        assert os.path.isfile(mock_path), "mcp-mock.json must exist"

    def test_mcp_mock_valid_json(self, mock_path):
        with open(mock_path) as f:
            data = json.load(f)
        assert "servers" in data

    def test_mcp_mock_has_billing_server(self, mock_path):
        data = json.load(open(mock_path))
        servers = data["servers"]
        assert any("billingdocument" in k for k in servers), \
            "mcp-mock.json must include billing document server"

    def test_mcp_mock_has_contract_server(self, mock_path):
        data = json.load(open(mock_path))
        servers = data["servers"]
        assert any("salescontract" in k for k in servers), \
            "mcp-mock.json must include sales contract server"

    def test_mcp_mock_tools_have_required_keys(self, mock_path):
        data = json.load(open(mock_path))
        for server_slug, server in data["servers"].items():
            for tool_name, tool in server["tools"].items():
                assert "description" in tool, f"{server_slug}.{tool_name} missing description"
                assert "input_schema" in tool, f"{server_slug}.{tool_name} missing input_schema"
                assert "mock_response" in tool, f"{server_slug}.{tool_name} missing mock_response"
