import asyncio, os, sys, tempfile, unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPTests(unittest.TestCase):
    def test_stdio(self):
        async def check(root):
            params=StdioServerParameters(command=sys.executable,args=["-m","messledger.mcp_server"],
                                         env=dict(os.environ,MESSLEDGER_HOME=root))
            async with stdio_client(params) as (read,write):
                async with ClientSession(read,write) as s:
                    await s.initialize()
                    tools=await s.list_tools()
                    self.assertIn("generate_monthly_ld",[t.name for t in tools.tools])
                    result=await s.call_tool("list_bills",{})
                    self.assertFalse(result.isError)
        with tempfile.TemporaryDirectory() as root: asyncio.run(check(root))
