from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field
from ail_agent import generate

server = FastMCP('AIL Studio')


class Task(BaseModel):
    title: str
    description: str
    folder: str = Field(default='', description='Relative folder, e.g. Data/Import')
    after: list[str] = Field(default_factory=list, description='Required predecessor titles. Empty starts immediately.')


@server.tool()
def plan_ail(project: str, summary: str, nodes: list[Task], create: bool = False) -> dict:
    """Preview an AIL workflow. Set create=true to create a new canvas and grouped Markdown under projects/. Never overwrites an existing project."""
    return generate(dict(project=project, summary=summary,
                         nodes=[node.model_dump() for node in nodes]), create)


if __name__ == '__main__':
    server.run(transport='stdio')
