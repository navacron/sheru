"""Pi, with image input turned on for a custom model server.

Harbor writes Pi's `models.json` for a custom server without an `input` field, and Pi then
treats the model as text only (`coding-agent/src/core/provider-composer.ts`). Sheru's tier 1
runs turn image input on, so this gives Pi the same setting (fairness rule 1). It is the only
change, and the report states it (rule 7). Use it as `-a evals.pi_agent:PiWithImages`.
"""

from typing import Any

from harbor.agents.installed.pi import Pi


class PiWithImages(Pi):
    def _build_custom_models_json(self, access: Any, model_id: str) -> dict[str, Any] | None:
        models_json = super()._build_custom_models_json(access, model_id)
        if models_json is not None:
            for provider in models_json["providers"].values():
                for model in provider["models"]:
                    model["input"] = ["text", "image"]
        return models_json
