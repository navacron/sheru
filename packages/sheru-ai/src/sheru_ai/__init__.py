"""Talk to any model through one set of messages."""

from .anthropic_provider import AnthropicProvider
from .errors import AuthError, ContextOverflowError, ProviderError, TransientError
from .fake import FakeProvider, reply
from .local import LOCAL_SERVERS, local_profile, normalize_base_url
from .openai_compat import OpenAICompatProvider
from .openai_responses import OpenAIResponsesProvider
from .types import (
    AssistantMessage,
    ContentBlock,
    ImageBlock,
    ImageType,
    Message,
    MessageDone,
    ModelProfile,
    ModelRequest,
    Provider,
    StopReason,
    StreamEvent,
    TextBlock,
    TextDelta,
    ThinkingBlock,
    ThinkingDelta,
    ToolCall,
    ToolResultMessage,
    ToolSpec,
    Usage,
    UserMessage,
    without_thinking,
)

__all__ = [
    "LOCAL_SERVERS",
    "normalize_base_url",
    "AnthropicProvider",
    "AssistantMessage",
    "AuthError",
    "ContentBlock",
    "ContextOverflowError",
    "FakeProvider",
    "ImageBlock",
    "ImageType",
    "Message",
    "MessageDone",
    "ModelProfile",
    "ModelRequest",
    "OpenAICompatProvider",
    "OpenAIResponsesProvider",
    "Provider",
    "ProviderError",
    "StopReason",
    "StreamEvent",
    "TextBlock",
    "TextDelta",
    "ThinkingBlock",
    "ThinkingDelta",
    "ToolCall",
    "ToolResultMessage",
    "ToolSpec",
    "TransientError",
    "Usage",
    "UserMessage",
    "local_profile",
    "reply",
    "without_thinking",
]
