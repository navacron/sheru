import pytest
from pydantic import BaseModel, Field
from sheru_agent import FunctionTool, ToolRegistry


class Args(BaseModel):
    """Not for the model."""

    title: str = Field(description="A real field that is called title")
    count: int = 1


def make(name="t"):
    return FunctionTool(name, "Does things", Args, None)


def test_schema_has_no_wasted_tokens():
    assert make().spec.parameters == {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "A real field that is called title"},
            "count": {"type": "integer", "default": 1},
        },
        "required": ["title"],
    }


def test_validation_message_names_the_field():
    assert make().validate({"title": "x"}) is None
    assert "count" in make().validate({"title": "x", "count": "many"})


def test_registry_keeps_order_and_rejects_duplicates():
    registry = ToolRegistry([make("b"), make("a")])
    assert [s.name for s in registry.specs()] == ["b", "a"]
    with pytest.raises(ValueError, match="already"):
        registry.add(make("a"))
