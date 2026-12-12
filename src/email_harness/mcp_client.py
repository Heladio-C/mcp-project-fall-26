"""Week 3: connect the agent to MCP tools (TODO 8 and optional TODO 9)."""

from .helpers import async_helpers


def _extract_text(item):
    """Extract text from an MCP content block, resource block, or prompt message."""
    if item is None:
        return ""
    if isinstance(item, str):
        return item

    text = getattr(item, "text", None)
    if isinstance(text, str):
        return text

    content = getattr(item, "content", None)
    if isinstance(content, list):
        return _join_text_blocks(content)
    if content is not None:
        return _extract_text(content)

    return ""


def _join_text_blocks(blocks, separator="\n"):
    """Join all non-empty text extracted from a sequence of MCP blocks."""
    parts = []
    for block in blocks or []:
        text = _extract_text(block)
        if text and text.strip():
            parts.append(text)
    return separator.join(parts)


def list_tools(server_url):
    """Return the MCP server's tools as dictionaries."""
    result = async_helpers.run_async(
        async_helpers.async_list_tools(server_url)
    )
    tools = []

    # Keep only the fields needed to describe each tool to Gemini.
    for tool in result.tools:
        tools.append(
            {
                "name": tool.name,
                "description": tool.description or "",
                "input_schema": tool.input_schema or {
                    "type": "object",
                    "properties": {},
                },
            }
        )

    return tools


def call_tool(server_url, tool_name, arguments):
    """Call one MCP tool and return its structured result or an error."""
    result = async_helpers.run_async(
        async_helpers.async_call_tool(
            server_url,
            tool_name,
            {} if arguments is None else arguments,
        )
    )

    if getattr(result, "is_error", False):
        error_text = _join_text_blocks(getattr(result, "content", None))
        return {"error": error_text or f"Tool '{tool_name}' failed."}

    structured_content = getattr(result, "structured_content", None)
    if structured_content is not None:
        return structured_content

    text_content = _join_text_blocks(getattr(result, "content", None))
    return {"result": text_content}


def read_resource(server_url, resource_uri):
    """Read a text resource from an MCP server."""
    result = async_helpers.run_async(
        async_helpers.async_read_resource(server_url, resource_uri)
    )

    text = _join_text_blocks(getattr(result, "contents", None))
    if not text.strip():
        raise ValueError(f"Resource '{resource_uri}' returned no text.")

    return text


def get_prompt(server_url, prompt_name, arguments=None):
    """Get a prompt from an MCP server and join its text messages."""
    result = async_helpers.run_async(
        async_helpers.async_get_prompt(
            server_url,
            prompt_name,
            {} if arguments is None else arguments,
        )
    )

    text = _join_text_blocks(
        getattr(result, "messages", None),
        separator="\n\n",
    )
    if not text.strip():
        raise ValueError(f"Prompt '{prompt_name}' returned no text messages.")

    return text