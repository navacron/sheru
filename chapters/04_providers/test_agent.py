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
