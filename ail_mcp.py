from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field
from pathlib import Path
from ail_agent import ROOT, generate

server = FastMCP('AIL Studio')
project_root = ROOT


class Task(BaseModel):
    title: str
    description: str
    folder: str = Field(default='', description='Relative folder, e.g. Data/Import')
    after: list[str] = Field(default_factory=list, description='Required predecessor titles. Empty starts immediately.')


@server.tool()
def plan_ail(project: str, summary: str, nodes: list[Task], create: bool = False) -> dict:
    """Preview an AIL workflow. Set create=true to create a new canvas and grouped Markdown under projects/. Never overwrites an existing project."""
    return generate(dict(project=project, summary=summary,
                         nodes=[node.model_dump() for node in nodes]), create, project_root)


def run(args):
    import argparse
    global project_root
    parser = argparse.ArgumentParser(prog='AIL-Studio --mcp')
    parser.add_argument('--projects', type=Path, default=ROOT)
    options = parser.parse_args(args)
    if not options.projects.is_absolute():
        parser.error('--projects requires an absolute directory')
    project_root = options.projects
    server.run(transport='stdio')


if __name__ == '__main__':
    import sys
    run(sys.argv[1:])
