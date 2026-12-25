"""Images in tool results, for both wire formats."""

from sheru_ai import (
    AssistantMessage,
    ImageBlock,
    ModelProfile,
    ModelRequest,
    ToolCall,
    ToolResultMessage,
    UserMessage,
    anthropic_provider,
    openai_compat,
)

SEES = ModelProfile(id="m", context_window=1000, max_output_tokens=100, image_input=True)
BLIND = SEES.model_copy(update={"image_input": False})
PNG = ImageBlock(mime_type="image/png", data="cG5n")
JPEG = ImageBlock(mime_type="image/jpeg", data="anBn")


def turn(*results: ToolResultMessage) -> list:
    calls = [ToolCall(id=r.call_id, name=r.tool_name, arguments={}) for r in results]
    return [
        UserMessage(text="look"),
        AssistantMessage(content=calls, stop_reason="tool_calls", model="m"),
        *results,
    ]


def result(call_id: str, text: str, images: list, is_error: bool = False) -> ToolResultMessage:
    return ToolResultMessage(
        call_id=call_id, tool_name="read", text=text, images=images, is_error=is_error
    )


def anthropic(model: ModelProfile, *results: ToolResultMessage) -> list[dict]:
    params = anthropic_provider.to_params(
        ModelRequest(model=model, system="", messages=turn(*results))
    )
    return params["messages"]


def openai(model: ModelProfile, *results: ToolResultMessage) -> list[dict]:
    params = openai_compat.to_params(ModelRequest(model=model, system="", messages=turn(*results)))
    return params["messages"]


def test_anthropic_puts_images_inside_the_tool_result():
    content = anthropic(SEES, result("a", "Image a.png", [PNG]))[-1]["content"]
    assert len(content) == 1
    inner = content[0]["content"]
    assert inner[0] == {"type": "text", "text": "Image a.png"}
    assert inner[1]["source"] == {"type": "base64", "media_type": "image/png", "data": "cG5n"}


def test_anthropic_moves_images_of_an_error_after_every_result():
    content = anthropic(
        SEES, result("a", "Image a.png", [PNG], is_error=True), result("b", "plain", [])
    )[-1]["content"]
    assert [b["type"] for b in content] == ["tool_result", "tool_result", "text", "image"]
    assert content[0]["content"] == "Image a.png"
    assert "a.png" in content[2]["text"]


def test_openai_sends_one_user_message_after_the_turns_results():
    messages = openai(SEES, result("a", "Image a.png", [PNG]), result("b", "Image b.jpg", [JPEG]))
    assert [m["role"] for m in messages] == ["user", "assistant", "tool", "tool", "user"]
    assert messages[2]["content"] == "Image a.png"
    parts = messages[-1]["content"]
    assert [p["type"] for p in parts] == ["text", "image_url", "text", "image_url"]
    assert "a.png" in parts[0]["text"] and "b.jpg" in parts[2]["text"]
    assert parts[3]["image_url"]["url"] == "data:image/jpeg;base64,anBn"


def test_images_stay_out_of_requests_for_models_without_image_input():
    for convert in (anthropic, openai):
        sent = str(convert(BLIND, result("a", "Image a.png", [PNG])))
        assert "cG5n" not in sent and "Image a.png" in sent


def test_user_images_come_before_the_text_for_both_vendors():
    message = UserMessage(text="what is this?", images=[PNG])
    request = ModelRequest(model=SEES, system="", messages=[message])
    blocks = anthropic_provider.to_params(request)["messages"][0]["content"]
    assert [b["type"] for b in blocks] == ["image", "text"]
    parts = openai_compat.to_params(request)["messages"][0]["content"]
    assert [p["type"] for p in parts] == ["image_url", "text"]
    blind = request.model_copy(update={"model": BLIND})
    assert openai_compat.to_params(blind)["messages"][0]["content"] == "what is this?"
    assert "cG5n" not in str(anthropic_provider.to_params(blind))
