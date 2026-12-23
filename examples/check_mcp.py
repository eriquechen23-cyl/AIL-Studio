"""Exercise the source or packaged server against a disposable project directory."""
import asyncio
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import os

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main(root):
    here = Path(__file__).resolve().parent
    plan = json.loads((here/'agent-plan.json').read_text(encoding='utf8'))
    if len(sys.argv)>1:
        cmd = str(Path(sys.argv[1]).resolve(strict=True))
        args = ['--mcp']
        env = {'PATH': str(Path(os.environ['SystemRoot'])/'System32')}
    else:
        cmd, args, env = sys.executable, [str(here.parent/'studio.py'),'--mcp'], None
    params = StdioServerParameters(command=cmd, args=args+['--projects',str(root)],env=env,cwd=str(root.parent))
    async with stdio_client(params) as pipes:
        async with ClientSession(*pipes) as client:
            await client.initialize()
            assert 'plan_ail' in [tool.name for tool in (await client.list_tools()).tools]
            for create in (False, True):
                result = await client.call_tool('plan_ail', dict(plan, create=create))
                assert not result.isError, result.content
                data = json.loads(result.content[0].text)
                assert data['created'] == create
                canvas = Path(data['canvas'])
                assert canvas.parent.parent == root and canvas.exists() == create
                print(data['canvas'], create)
            assert json.loads(canvas.read_text(encoding='utf8'))['project'] == plan['project']
            assert (canvas.with_suffix('.spec')/'INDEX.md').is_file()
            assert (await client.call_tool('plan_ail', dict(plan,create=True))).isError
    assert canvas.is_file()


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        asyncio.run(asyncio.wait_for(main(Path(tmp)/'AIL 專案'),timeout=60))
