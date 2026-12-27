import asyncio
import json
from types import SimpleNamespace

from openai.types.chat import ChatCompletionChunk


def chunk(content=None, finish=None, usage=None, tool=None):
    delta = {"content": content} if content else {}
    if tool:
        delta["tool_calls"] = [{"index": 0, "id": "c1", "type": "function", "function": tool}]
    data = {"id": "x", "object": "chat.completion.chunk", "created": 0, "model": "m"}
    data["choices"] = [] if usage else [{"index": 0, "delta": delta, "finish_reason": finish}]
    if usage:
        data["usage"] = usage | {"total_tokens": 0}
    return ChatCompletionChunk.model_validate(data)


class Stream:
    def __init__(self, chunks):
        self.chunks = iter(chunks)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *error):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self.chunks)
        except StopIteration:
            raise StopAsyncIteration from None


class Model:
    """Plays back replies, streamed. The parent and its children share it, so the script lists
    their replies in the order the requests are made."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **request):
        self.requests.append(json.loads(json.dumps(request)))
        reply = self.replies.pop(0)
        usage = {"prompt_tokens": 100, "completion_tokens": 20}
        if isinstance(reply, dict):  # a tool call
            chunks = [chunk(tool=reply, finish="tool_calls")]
        else:
            chunks = [chunk(reply), chunk(finish="stop")]
        return Stream([*chunks, chunk(usage=usage)])


def tool(name, **arguments):
    return {"name": name, "arguments": json.dumps(arguments)}


def task(agent, prompt):
    return tool("task", agent=agent, prompt=prompt)


def start(agent, model, parent_hooks=()):
    subagents = agent.Subagents(model, agent.Profile(model="m"), list(parent_hooks))
    agent.add_subagents(subagents)
    return subagents


def run(agent, model, tmp_path, text="go", hooks=()):
    messages = [agent.User(text=text)]
    profile = agent.Profile(model="m")
    asyncio.run(agent.agent_loop(model, profile, messages, tmp_path, list(hooks)))
    return messages


def names(request):
    return {t["function"]["name"] for t in request["tools"]}


def test_the_parent_sees_one_answer_and_the_child_only_its_task(agent, tmp_path):
    (tmp_path / "app.py").write_text("def main():\n    print('hi')\n")
    model = Model(
        task("explore", "Where is main defined?"),  # the parent
        tool("read", path="app.py"),  # the child
        tool("bash", command="grep -n main app.py"),  # the child
        "main is in app.py, line 1.",  # the child's answer
        "It is in app.py.",  # the parent
    )
    start(agent, model)
    messages = run(agent, model, tmp_path, "find main")
    results = [m for m in messages if isinstance(m, agent.ToolResult)]
    assert [r.text for r in results] == ["main is in app.py, line 1."]  # one result, no reads
    child = model.requests[1]
    user = [m for m in child["messages"] if m["role"] == "user"]
    assert [m["content"] for m in user] == ["Where is main defined?"]  # not "find main"
    assert "exploring this project for another agent" in child["messages"][0]["content"]
    assert names(child) == {"read", "bash"}  # and no task: one level only
    assert "task" in names(model.requests[0])


def test_explore_is_refused_anything_that_would_ask(agent, tmp_path):
    model = Model(
        task("explore", "look around"),
        tool("bash", command="echo hi > out.txt"),
        tool("bash", command="rm -rf src"),
        tool("write", path="out.txt", content="x"),
        tool("task", agent="explore", prompt="go deeper"),
        "I could not change anything.",
        "ok",
    )
    (tmp_path / "src").mkdir()
    start(agent, model)
    run(agent, model, tmp_path)
    assert not (tmp_path / "out.txt").exists() and (tmp_path / "src").is_dir()
    refused = [r["messages"][-1]["content"] for r in model.requests[2:6]]
    assert all(text.startswith("Error: not run.") for text in refused)
    assert "cannot use write" in refused[2] and "cannot use task" in refused[3]


def test_a_worker_asks_through_the_parents_permissions(agent, tmp_path):
    asked = []
    permissions = agent.Permissions(tmp_path, ask=lambda question: asked.append(question) or "y")
    model = Model(
        task("worker", "Create notes.txt"),
        tool("bash", command="touch notes.txt"),
        "Created notes.txt.",
        "Done.",
    )
    start(agent, model, [permissions])
    run(agent, model, tmp_path, hooks=[permissions])
    assert (tmp_path / "notes.txt").exists()
    assert len(asked) == 1 and "touch notes.txt" in asked[0]  # the task itself did not ask
    assert names(model.requests[1]) == {"read", "write", "edit", "bash"}


def test_a_child_stops_at_its_turn_limit(agent, tmp_path):
    (tmp_path / "a.txt").write_text("a")
    agent.CHILD_TURNS = 2
    model = Model(
        task("explore", "look forever"),
        tool("read", path="a.txt"),
        tool("read", path="a.txt"),
        "Gave up.",
    )
    start(agent, model)
    messages = run(agent, model, tmp_path)
    assert messages[2].text.startswith("Error: the explore agent stopped after 2 turns")


def test_a_long_answer_is_cut(agent, tmp_path):
    model = Model(task("explore", "everything"), "x" * 20_000, "ok")
    start(agent, model)
    messages = run(agent, model, tmp_path)
    assert messages[2].text.endswith("[the rest of the answer was cut off]")
    assert len(messages[2].text) < 9_000


def test_the_childrens_tokens_are_counted_apart(agent, tmp_path):
    model = Model(task("explore", "look"), tool("bash", command="ls"), "found it", "done")
    subagents = start(agent, model)
    run(agent, model, tmp_path)
    assert subagents.tasks == 1
    assert subagents.usage.input_tokens == 200  # the child's two requests, not the parent's
    assert subagents.usage.output_tokens == 40
