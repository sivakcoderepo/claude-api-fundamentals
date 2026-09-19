"""
16_mcp_raw_client.py -- Talking MCP without Claude in the picture at all.

This is the missing piece between "I wrote an MCP server" and "Claude uses
my MCP server": the raw MCP CLIENT. It starts 15_mcp_server.py as a child
process, speaks the MCP protocol to it, asks it what tools it has, and
calls one. No API key needed -- this whole script never talks to Claude.

Understanding this step matters because it's what's happening UNDER any
Claude+MCP integration, whether you write it yourself (script 17) or let
Anthropic's MCP connector do it for you against a remote server.

Needs:   pip install mcp

Run it:   python 16_mcp_raw_client.py
"""

import asyncio

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main():
    # -----------------------------------------------------------------
    # Describe HOW to start the server: run `python 15_mcp_server.py`
    # as a subprocess. stdio_client launches it and wires its stdin/
    # stdout up as the communication channel.
    # -----------------------------------------------------------------
    server_params = StdioServerParameters(
        command="python",
        args=["15_mcp_server.py"],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            # MCP requires a handshake before anything else works --
            # client and server exchange protocol versions and
            # capabilities. Skipping this raises an error on your very
            # next call.
            await session.initialize()
            print("Handshake complete.\n")

            # -------------------------------------------------------
            # Ask the server what tools it has. This is the MCP
            # equivalent of Claude's `tools=[...]` list -- except
            # instead of YOU writing it by hand, you're fetching it
            # live from whoever wrote the server. Change a tool over
            # in script 15 and this list updates automatically, no
            # copy-pasting a schema between files.
            # -------------------------------------------------------
            tools_result = await session.list_tools()
            print("Tools this server offers:")
            for tool in tools_result.tools:
                print(f"  - {tool.name}: {tool.description}")
                print(f"    schema: {tool.input_schema}")
            print()

            # -------------------------------------------------------
            # Call a tool by name, same shape as a Claude tool_use
            # block: a name and an input dict.
            # -------------------------------------------------------
            result = await session.call_tool("get_server_time", {})
            print("get_server_time() ->", result.content[0].text)

            result = await session.call_tool("add_numbers", {"a": 4, "b": 5})
            print("add_numbers(4, 5) ->", result.content[0].text)


# ---------------------------------------------------------------------------
# Everything above is `async` -- MCP communication happens over a stream,
# not a single request/response like the Messages API, so the SDK is
# built on asyncio throughout. asyncio.run() is the entry point that
# starts the async event loop and runs main() inside it.
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    asyncio.run(main())

# ---------------------------------------------------------------------------
# Run this from the SAME directory as 15_mcp_server.py -- the
# StdioServerParameters above launches it with a relative path. If you get
# "No such file or directory," check your working directory matches.
#
# Expected output:
#
#   Handshake complete.
#
#   Tools this server offers:
#     - get_server_time: Get the current UTC time from the server.
#       schema: {...}
#     - add_numbers: Add two numbers together and return the sum.
#       schema: {...}
#
#   get_server_time() -> 2026-08-19 ...
#   add_numbers(4, 5) -> 4.0 + 5.0 = 9.0
# ---------------------------------------------------------------------------
