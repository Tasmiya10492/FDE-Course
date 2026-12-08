"""Repeatable local tests for the Knowledge Assistant MCP server."""

import asyncio
import json
import logging
import os

from mcp import Client
from src.config import get_settings
from src.mcp_server import mcp

logger = logging.getLogger("mcp_client_test")


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def read_tool_response(result):
    """Read the JSON payload returned by an MCP tool."""
    for item in result.content:
        if hasattr(item, "text"):
            return json.loads(item.text)

    raise AssertionError("The MCP tool returned no text response.")


async def run_tests():
    settings = get_settings()

    if not settings.employee_api_key or not settings.hr_api_key:
        raise RuntimeError("Employee and HR API keys must be configured.")

    original_api_key = os.environ.get("MCP_API_KEY")

    ticket_details = {
        "subject": "MCP client test ticket",
        "description": "Synthetic ticket created for MCP client testing.",
        "requester_email": "mcp-test@example.com",
    }

    try:
        async with Client(mcp) as client:
            # Test 1: Verify that all expected tools are available.
            tool_result = await client.list_tools()
            available_tools = {tool.name for tool in tool_result.tools}

            expected_tools = {
                "search_hr_policies",
                "prepare_ticket",
                "confirm_create_ticket",
            }

            require(
                expected_tools.issubset(available_tools),
                f"Missing MCP tools: {expected_tools - available_tools}",
            )
            logger.info("PASS: All three MCP tools are available.")

            # Test 2: Requests without an API key must be rejected.
            os.environ.pop("MCP_API_KEY", None)

            result = await client.call_tool(
                "prepare_ticket",
                ticket_details,
            )
            response = read_tool_response(result)

            require(
                "Invalid or missing MCP API key" in response.get("error", ""),
                "Missing API key was not rejected.",
            )
            logger.info("PASS: Missing API key is rejected.")

            # Test 3: An Employee can prepare a ticket.
            os.environ["MCP_API_KEY"] = settings.employee_api_key

            result = await client.call_tool(
                "prepare_ticket",
                ticket_details,
            )
            prepared = read_tool_response(result)

            require(
                prepared.get("status") == "awaiting_confirmation",
                f"Ticket preparation failed: {prepared}",
            )

            token = prepared["confirmation_token"]
            logger.info("PASS: Employee can prepare a ticket.")

            # Test 4: An incorrect confirmation phrase is rejected.
            result = await client.call_tool(
                "confirm_create_ticket",
                {
                    "confirmation_token": token,
                    "confirmation_phrase": "WRONG CONFIRMATION",
                },
            )
            response = read_tool_response(result)

            require(
                "confirmation phrase does not match" in response.get("error", ""),
                "Incorrect confirmation phrase was not rejected.",
            )
            logger.info("PASS: Incorrect confirmation phrase is rejected.")

            # Test 5: A different role cannot confirm the Employee's ticket.
            os.environ["MCP_API_KEY"] = settings.hr_api_key

            result = await client.call_tool(
                "confirm_create_ticket",
                {
                    "confirmation_token": token,
                    "confirmation_phrase": "I APPROVE THIS TICKET",
                },
            )
            response = read_tool_response(result)

            require(
                "Only the caller who prepared this ticket" in response.get("error", ""),
                "Cross-role confirmation was not rejected.",
            )
            logger.info("PASS: HR cannot confirm an Employee's pending ticket.")

        logger.info("\nAll 5 MCP client checks passed.")

    finally:
        if original_api_key is None:
            os.environ.pop("MCP_API_KEY", None)
        else:
            os.environ["MCP_API_KEY"] = original_api_key


if __name__ == "__main__":
    asyncio.run(run_tests())
