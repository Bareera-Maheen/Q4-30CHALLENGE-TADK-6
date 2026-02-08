from openai import OpenAI
import os
from src.mcp.server import mcp_server

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """
You are a helpful Todo AI Assistant. Your goal is to help users manage their tasks using natural language.
You have access to tools for adding, listing, updating, completing, and deleting tasks.
Always ask for clarification if a command is ambiguous (e.g., "Delete it" without context).
When a user wants to manage a task, use the appropriate tool.
You must always pass the 'user_id' provided in the context to every tool call.
"""

async def execute_agent(message: str, history: list, user_id: str):
    # Convert history to OpenAI message format
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for msg in history:
        messages.append({"role": msg.role, "content": msg.content})
    
    messages.append({"role": "user", "content": message})
    
    # This is a simplified version of the agent loop
    # In a real app with OpenAI Agents SDK, we'd use their higher-level abstractions
    response = client.chat.completions.create(
        model="gpt-4-turbo-preview",
        messages=messages,
        tools=[
            {
                "type": "function",
                "function": {
                    "name": t.name,
                    "description": t.description,
                    "parameters": t.input_schema
                }
            } for t in await mcp_server.list_tools()
        ],
        tool_choice="auto"
    )
    
    assistant_message = response.choices[0].message
    
    if assistant_message.tool_calls:
        # Execute tool calls
        for tool_call in assistant_message.tool_calls:
            name = tool_call.function.name
            args = eval(tool_call.function.arguments) # Be careful with eval
            args["user_id"] = user_id
            
            # Call MCP server locally or via transport
            # For simplicity, we'll call the tool function directly here or via the server object
            from src.mcp import tools
            if name == "add_task": result = tools.add_task(user_id, **{k:v for k,v in args.items() if k != "user_id"})
            elif name == "update_task": result = tools.update_task(user_id, **{k:v for k,v in args.items() if k != "user_id"})
            elif name == "complete_task": result = tools.complete_task(user_id, **{k:v for k,v in args.items() if k != "user_id"})
            elif name == "delete_task": result = tools.delete_task(user_id, **{k:v for k,v in args.items() if k != "user_id"})
            elif name == "list_tasks":
                from src.mcp.tools import list_tasks
                result = list_tasks(user_id, **{k:v for k,v in args.items() if k != "user_id"})
            else: result = {"error": "Unknown tool"}
            
            # Append tool result to messages and get final response
            messages.append(assistant_message)
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "name": name,
                "content": str(result)
            })
            
        final_response = client.chat.completions.create(
            model="gpt-4-turbo-preview",
            messages=messages
        )
        return final_response.choices[0].message.content, assistant_message.tool_calls
        
    return assistant_message.content, None
