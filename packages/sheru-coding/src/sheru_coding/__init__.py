"""Turn the general loop into a coding agent."""

from .advisor import Advisor, AdvisorChoice
from .agent import CodingAgent, core_tools
from .context import Budget, ContextManager, elide, estimate
from .files import MAX_IMAGE_BYTES, FileState, file_tools, image_type, load_image
from .mcp import Mcp, McpError, ServerConfig, load_servers
from .output import OutputCap, cap
from .permissions import (
    ApprovalReply,
    ApprovalRequest,
    Approver,
    Permissions,
    check_command,
    check_path,
)
from .prompt import project_instructions, system_prompt
from .shell import shell_tool
from .skills import Skill, find_skills, is_trusted, trust
from .subagents import ReadOnly, Subagents, TaskArgs
from .todo import Todo, TodoArgs

__all__ = [
    "Advisor",
    "AdvisorChoice",
    "MAX_IMAGE_BYTES",
    "Mcp",
    "Todo",
    "TodoArgs",
    "McpError",
    "ServerConfig",
    "load_servers",
    "ApprovalReply",
    "Budget",
    "ContextManager",
    "ApprovalRequest",
    "Approver",
    "CodingAgent",
    "FileState",
    "OutputCap",
    "Permissions",
    "cap",
    "check_command",
    "check_path",
    "core_tools",
    "elide",
    "estimate",
    "file_tools",
    "image_type",
    "load_image",
    "project_instructions",
    "shell_tool",
    "ReadOnly",
    "Skill",
    "Subagents",
    "TaskArgs",
    "find_skills",
    "is_trusted",
    "trust",
    "system_prompt",
]
