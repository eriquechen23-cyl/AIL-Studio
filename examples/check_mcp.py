"""Run with the SDK environment to generate the sample project once."""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    here = Path(__file__).resolve().parent
    plan = json.loads((here/'agent-plan.json').read_text(encoding='utf8'))
    params = StdioServerParameters(command=sys.executable, args=[str(here.parent/'ail_mcp.py')])
    async with stdio_client(params) as pipes:
        async with ClientSession(*pipes) as client:
            await client.initialize()
            assert 'plan_ail' in [tool.name for tool in (await client.list_tools()).tools]
            for create in (False, True):
                result = await client.call_tool('plan_ail', dict(plan, create=create))
                assert not result.isError, result.content
                data = json.loads(result.content[0].text)
                assert data['created'] == create
                print(data['canvas'], create)


if __name__ == '__main__':
    asyncio.run(main())
