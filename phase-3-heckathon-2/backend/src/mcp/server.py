from mcp.server.fastapi import FastApiServer
from mcp.types import Tool, TextContent, ImageContent, EmbeddedResource
from typing import List, Union

from src.mcp import tools

mcp_server = FastApiServer("todo-mcp-server")

@mcp_server.list_tools()
async def list_tools() -> List[Tool]:
    return [
        Tool(
            name="add_task",
            description="Add a new todo task",
            input_schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]},
                    "deadline": {"type": "string", "format": "date-time"}
                },
                "required": ["title"]
            }
        ),
        Tool(
            name="update_task",
            description="Update an existing task",
            input_schema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "format": "uuid"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]}
                },
                "required": ["task_id"]
            }
        ),
        Tool(
            name="complete_task",
            description="Mark a task as completed",
            input_schema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "format": "uuid"}
                },
                "required": ["task_id"]
            }
        ),
        Tool(
            name="delete_task",
            description="Delete a task",
            input_schema={
                "type": "object",
                "properties": {
                    "task_id": {"type": "string", "format": "uuid"}
                },
                "required": ["task_id"]
            }
        ),
        Tool(
            name="list_tasks",
            description="List and filter tasks",
            input_schema={
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["pending", "completed"]},
                    "priority": {"type": "string", "enum": ["low", "medium", "high"]}
                }
            }
        )
    ]

@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> List[Union[TextContent, ImageContent, EmbeddedResource]]:
    user_id = arguments.pop("user_id", None)
    if not user_id:
        return [TextContent(type="text", text="Error: user_id is required")]

    if name == "add_task":
        result = tools.add_task(user_id, **arguments)
    elif name == "update_task":
        result = tools.update_task(user_id, **arguments)
    elif name == "complete_task":
        result = tools.complete_task(user_id, **arguments)
    elif name == "delete_task":
        result = tools.delete_task(user_id, **arguments)
    elif name == "list_tasks":
        result = tools.list_tasks(user_id, **arguments)
    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    return [TextContent(type="text", text=str(result))]
