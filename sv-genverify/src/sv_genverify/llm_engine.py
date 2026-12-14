import re
import ollama
from pydantic import BaseModel, Field
from sv_genverify.parser import ModuleSpec


class GeneratedSVBlocks(BaseModel):
    sva_assertions: str = Field(
        description=(
            "SystemVerilog concurrent assertions using raw interface signal names (NO 'vif.' prefix). "
            "Every 'property p_name; ... endproperty' MUST have a matching "
            "'assert property (p_name) else $error(\"SVA failed: p_name\");'."
        )
    )
    driver_body: str = Field(
        description=(
            "Non-blocking assignments ('<=') driving ALL non-clock, non-reset input ports on 'vif' "
            "from 'req' (e.g., 'vif.wr_en <= req.wr_en;'). "
            "Do NOT include 'task', 'endtask', or '@(posedge ...)'—those are already in the template."
        )
    )


def _sanitize_sva(code: str) -> str:
    cleaned = re.sub(r"^```[a-zA-Z0-9_]*\n", "", code.strip())
    cleaned = re.sub(r"\n```$", "", cleaned).strip()
    # Strip accidental 'vif.' prefixes since SVA lives directly inside the interface
    cleaned = cleaned.replace("vif.", "")
    return cleaned


def _sanitize_driver_body(code: str, spec: ModuleSpec) -> str:
    cleaned = re.sub(r"^```[a-zA-Z0-9_]*\n", "", code.strip())
    cleaned = re.sub(r"\n```$", "", cleaned).strip()
    # Remove any accidental task headers or clock waits if emitted
    lines = [
        line for line in cleaned.splitlines()
        if not line.strip().startswith(("task ", "virtual task", "endtask", "@(posedge"))
    ]
    result = "\n".join(lines).strip()

    # Deterministic fallback if LLM output is empty or malformed
    if not result:
        inputs = [p.name for p in spec.ports if p.direction == "in" and not p.is_clock and not p.is_reset]
        result = "\n".join(f"vif.{sig} <= req.{sig};" for sig in inputs)
    return result


def generate_verification_blocks(
    module_spec: ModuleSpec,
    design_spec_text: str = "",
    model: str = "qwen2.5-coder:7b",
) -> GeneratedSVBlocks:
    """Calls local Ollama with structured JSON output to generate SVA and Driver body."""

    input_signals = [p.name for p in module_spec.ports if p.direction == "in" and not p.is_clock and not p.is_reset]

    system_prompt = (
        "You are a Principal ASIC Verification Engineer writing IEEE 1800 SystemVerilog.\n"
        "RULES:\n"
        "1. Output ONLY raw SystemVerilog statements in each JSON field. Never use markdown fences.\n"
        "2. In `sva_assertions`: Reference signals directly by name (e.g. `clk`, `rst_n`, `wr_en`), NEVER use `vif.`. "
        "Every `property p_x; ... endproperty` MUST be followed by `assert property (p_x) else $error(\"SVA failed: p_x\");`.\n"
        "3. In `driver_body`: Write ONLY the assignments inside `drive_item` (e.g. `vif.wr_en <= req.wr_en;`). "
        "Do NOT write `task`, `endtask`, `begin`, `end`, or `@(posedge ...)`. Never drive clock or reset."
    )

    user_prompt = f"""
### Parsed RTL Interface (JSON)
{module_spec.model_dump_json(indent=2)}

### Design Specification
{design_spec_text.strip() if design_spec_text.strip() else "Standard synchronous protocol."}

### Input Signals to Drive in `driver_body`
{input_signals}

Generate `sva_assertions` and `driver_body` for `{module_spec.module_name}`.
"""

    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        format=GeneratedSVBlocks.model_json_schema(),
        options={"temperature": 0.05, "num_ctx": 8192},
    )

    blocks = GeneratedSVBlocks.model_validate_json(response["message"]["content"])
    blocks.sva_assertions = _sanitize_sva(blocks.sva_assertions)
    blocks.driver_body = _sanitize_driver_body(blocks.driver_body, module_spec)
    return blocks
