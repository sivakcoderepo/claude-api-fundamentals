"""
17_mcp_plus_claude.py -- The capstone: MCP server + Claude, wired together.

Script 16 proved the MCP server works, with no Claude involved. This
script closes the loop: same server (15_mcp_server.py, unchanged), but now
Claude is the one deciding when to call its tools.

Compare this to script 10 (the plain agentic loop). There, YOU wrote:
    - the `tools = [...]` schema list, by hand
    - TOOL_FUNCTIONS, a dict mapping names to local Python functions
    - the while-loop that runs a tool and sends back a tool_result

Here, the MCP server supplies the schema (script 16 already showed you
that), and `tool_runner` supplies the loop. You write almost none of the
plumbing yourself -- which is the whole value proposition of combining
MCP with Tool Runner: schemas can't drift from implementations (because
the server generates its own schema), and you don't hand-write the
tool_use / tool_result round trip.

Needs:   pip install "anthropic[mcp]"
         ANTHROPIC_API_KEY set

Run it:   python 17_mcp_plus_claude.py
"""

import asyncio

from anthropic import AsyncAnthropic
from anthropic.lib.tools.mcp import async_mcp_tool
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

client = AsyncAnthropic()


async def main():
    server_params = StdioServerParameters(
        command="python",
        args=["15_mcp_server.py"],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as mcp_session:
            await mcp_session.initialize()

            # ---------------------------------------------------------
            # Ask the MCP server what it can do (same call as script 16),
            # then convert each MCP tool into something the Claude SDK's
            # Tool Runner understands, via async_mcp_tool. This is the
            # bridge: MCP's tool format on one side, Anthropic's tool
            # format on the other, and this helper is the adapter.
            # ---------------------------------------------------------
            tools_result = await mcp_session.list_tools()
            claude_tools = [
                async_mcp_tool(tool, mcp_session) for tool in tools_result.tools
            ]
            print(f"Loaded {len(claude_tools)} tool(s) from the MCP server:")
            for t in tools_result.tools:
                print(f"  - {t.name}")
            print()

            # ---------------------------------------------------------
            # Tool Runner replaces the hand-written while-loop from
            # script 10. Hand it the tools and it manages: calling
            # Claude, noticing tool_use blocks, running each tool
            # (routing MCP tool calls back to the MCP server for you),
            # sending tool_results back, and repeating until Claude is
            # done talking.
            # ---------------------------------------------------------
            runner = client.beta.messages.tool_runner(
                model="claude-sonnet-5",
                max_tokens=1024,
                tools=claude_tools,
                messages=[
                    {
                        "role": "user",
                        "content": "What time is it on the server right now, "
                                   "and also, what's 17 plus 25?",
                    }
                ],
            )

            # until_done() drives the whole loop and returns the final
            # message once Claude stops requesting tools.
            final_message = await runner.until_done()

            print("=" * 60)
            print("FINAL ANSWER")
            print("=" * 60)
            for block in final_message.content:
                if block.type == "text":
                    print(block.text)


if __name__ == "__main__":
    asyncio.run(main())

# ---------------------------------------------------------------------------
# THE FULL PICTURE, DOMAIN 1 + DOMAIN 2 TOGETHER:
#
#   Claude's perspective:  unchanged. It still just sees tool_use /
#                           tool_result, exactly like script 08's fake
#                           get_weather tool.
#
#   What actually runs:    a real, separate process (15_mcp_server.py),
#                           speaking a standardized protocol, whose
#                           schema was generated from the server's own
#                           code instead of copy-pasted by you.
#
#   What changed vs script 10:  you deleted the tools list, the
#                           TOOL_FUNCTIONS dict, and the while loop.
#                           Tool Runner and the MCP client together do
#                           what that hand-written code used to do.
#
# Try this: open 15_mcp_server.py, add a third @mcp.tool() function, save
# it, and rerun this script WITHOUT changing a single line here. The new
# tool shows up in "Loaded N tool(s)" automatically -- that's the schema-
# never-drifts-from-implementation property MCP is built around.
# ---------------------------------------------------------------------------
