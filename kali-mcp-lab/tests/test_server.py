"""In-memory MCP tests: no Docker, no network, no provider keys required.

Every test is synchronous so plain `pytest` works without pytest-asyncio,
and `python -m unittest` / `python tests/run_tests.py` work with zero extras.
"""

from __future__ import annotations

import asyncio
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("KALI_MCP_AUTHORIZED_CIDRS", "127.0.0.1/32")

from mcp import Client  # noqa: E402
from server import mcp  # noqa: E402

EXPECTED_TOOLS = {
    "kali_status",
    "discover_hosts",
    "nmap_service_scan",
    "inspect_http_headers",
    "inspect_tls",
    "web_misconfiguration_check",
    "analyze_scan_output",
    "generate_report",
}


def _run(coro):
    return asyncio.run(coro)


class TestKaliMcpLab(unittest.TestCase):
    def test_tools_are_registered(self) -> None:
        async def scenario():
            async with Client(mcp) as client:
                return {tool.name for tool in (await client.list_tools()).tools}

        self.assertTrue(EXPECTED_TOOLS <= _run(scenario()))

    def test_analyze_scan_output_parses_inventory(self) -> None:
        sample = """Starting Nmap 7.95 ( https://nmap.org ) at 2026-12-27 12:00 UTC
Nmap scan report for dvwa (127.0.0.1)
Host is up (0.00012s latency).
PORT   STATE SERVICE VERSION
80/tcp open  http    Apache httpd 2.4.58
443/tcp open  https   nginx
"""

        async def scenario():
            async with Client(mcp) as client:
                return await client.call_tool("analyze_scan_output", {"scan_text": sample})

        payload = _run(scenario()).structured_content
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["host_count"], 1)
        self.assertEqual(payload["open_port_count"], 2)
        self.assertEqual(payload["hosts"][0]["ports"][0]["service"], "http")

    def test_generate_report_markdown_and_json(self) -> None:
        findings = [{"severity": "high", "finding": "Exposed .env", "remediation": "Block dotfiles"}]

        async def scenario():
            async with Client(mcp) as client:
                md = await client.call_tool("generate_report", {"findings": findings, "format": "markdown"})
                js = await client.call_tool("generate_report", {"findings": findings, "format": "json"})
                return md.structured_content, js.structured_content

        md, js = _run(scenario())
        self.assertIn("Exposed .env", md["report"])
        self.assertIn('"total_findings": 1', js["report"])

    def test_authorization_rejects_unapproved_target(self) -> None:
        async def scenario():
            async with Client(mcp) as client:
                return await client.call_tool("nmap_service_scan", {"target": "8.8.8.8"})

        payload = _run(scenario()).structured_content
        self.assertEqual(payload["status"], "denied")
        self.assertIn("outside authorized networks", payload["error"])

    def test_lab_acknowledgement_required(self) -> None:
        async def scenario():
            async with Client(mcp) as client:
                return await client.call_tool("web_misconfiguration_check", {"target": "127.0.0.1"})

        payload = _run(scenario()).structured_content
        self.assertEqual(payload["status"], "denied")
        self.assertIn("confirm_lab=True", payload["error"])


if __name__ == "__main__":
    unittest.main()
