import copy
from contextlib import nullcontext
from types import SimpleNamespace as Obj


class FakeAnthropic:
    def __init__(self, *script) -> None:
        self.script = list(script)
        self.requests: list[dict] = []
        self.messages = Obj(stream=self._stream)

    def _stream(self, **request):
        self.requests.append(copy.deepcopy(request))
        content = self.script.pop(0)
        stop = "tool_use" if any(b.type == "tool_use" for b in content) else "end_turn"
        usage = Obj(
            input_tokens=5,
            output_tokens=2,
            cache_read_input_tokens=90,
            cache_creation_input_tokens=None,
        )
        reply = Obj(content=content, stop_reason=stop, usage=usage)
        return nullcontext(Obj(get_final_message=lambda: reply))


def test_the_same_loop_runs_on_openai(agent, fake, call, tmp_path):
    client = fake([call("bash", command="echo hi")], "done")
    messages = [agent.User("go")]
    reply = agent.agent_loop(agent.openai_provider(client, "m"), messages, tmp_path)
    assert reply.text == "done"
    sent = client.requests[1]["messages"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "tool"]
    assert sent[2]["tool_calls"][0]["id"] == sent[3]["tool_call_id"]


def test_the_same_loop_runs_on_anthropic(agent, tmp_path):
    thinking = Obj(type="thinking", thinking="", signature="SIG")
    calls = [Obj(type="tool_use", id=i, name="bash", input={"command": f"echo {i}"}) for i in "ab"]
    client = FakeAnthropic([thinking, *calls], [Obj(type="text", text="done")])
    messages = [agent.User("go")]
    reply = agent.agent_loop(agent.anthropic_provider(client, "m"), messages, tmp_path)
    assert (reply.text, reply.input_tokens) == ("done", 95)
    sent = client.requests[1]["messages"]
    assert [m["role"] for m in sent] == ["user", "assistant", "user"]
    assert sent[1]["content"] == [thinking, *calls]
    assert [b["tool_use_id"] for b in sent[2]["content"]] == ["a", "b"]


def test_invalid_json_becomes_an_error_result(agent, fake, tmp_path):
    client = fake([{"name": "bash", "arguments": "{oops"}], "ok")
    messages = [agent.User("go")]
    agent.agent_loop(agent.openai_provider(client, "m"), messages, tmp_path)
    assert "expected arguments like" in messages[2].text


PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8


def test_look_returns_a_png_and_refuses_anything_else(agent, tmp_path):
    (tmp_path / "shot.png").write_bytes(PNG)
    (tmp_path / "notes.txt").write_text("hello")
    image = agent.look("c1", {"path": "shot.png"}, tmp_path)
    assert image.text == "Image shot.png" and len(image.images) == 1
    assert agent.look("c2", {"path": "notes.txt"}, tmp_path).images == []


def test_openai_sends_images_after_the_tool_messages(agent, fake, call):
    client = fake("I see it")
    messages = [
        agent.User("look"),
        agent.Assistant("", [agent.ToolCall("a", "look", {}), agent.ToolCall("b", "bash", {})]),
        agent.ToolResult("a", "Image shot.png", ["UE5H"]),
        agent.ToolResult("b", "(exit code 0)"),
    ]
    agent.openai_provider(client, "m")(agent.SYSTEM, messages, agent.TOOLS)
    sent = client.requests[0]["messages"]
    assert [m["role"] for m in sent] == ["system", "user", "assistant", "tool", "tool", "user"]
    assert sent[3]["content"] == "Image shot.png"  # the tool message keeps only text
    assert sent[5]["content"][0]["image_url"]["url"] == "data:image/png;base64,UE5H"


def test_anthropic_puts_images_inside_the_result(agent, tmp_path):
    (tmp_path / "shot.png").write_bytes(PNG)
    use = Obj(type="tool_use", id="a", name="look", input={"path": "shot.png"})
    client = FakeAnthropic([use], [Obj(type="text", text="I see it")])
    agent.agent_loop(agent.anthropic_provider(client, "m"), [agent.User("look")], tmp_path)
    result = client.requests[1]["messages"][2]["content"][0]
    assert result["content"][0] == {"type": "text", "text": "Image shot.png"}
    assert result["content"][1]["source"]["media_type"] == "image/png"
