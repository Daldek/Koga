"""Szkarpawa's contract suite on Koga (Nogat ERR-3, AGI-5.13, AGI-6.6, AGI-7.1).

The errors of the command line, the MCP server and the OpenAPI document against the
catalog, and the library: every public name, what importing the package loads and a
consumer under ``mypy --strict``.
"""

from szkarpawa.testing.contract import ToolContract

from koga.tool import TOOL


class TestKoga(ToolContract):
    tool = TOOL
