# SV-GenVerify

**Offline, LLM-assisted UVM 1.2 testbench and SystemVerilog Assertion (SVA) generator**

SV-GenVerify is a Python command-line tool that takes a Verilog/SystemVerilog RTL source file and, optionally, a natural-language design specification. It parses the RTL interface with **pyslang**, asks a **local Ollama model** for protocol-specific driver statements and SVA properties, and combines those results with **Jinja2 templates** to scaffold a five-file UVM-style verification environment.

The project is designed around a local-first workflow: RTL and specifications are sent to the Ollama service running on your own machine rather than to a hosted LLM API. This avoids uploading design inputs to a cloud model as part of this tool's normal generation flow. Local operation still depends on how your machine, Ollama installation, and model are configured.

> **Project status:** The included synchronous FIFO example has been run through the CLI, and the included Python pipeline test passes (`1 passed`). This is a testbench generator/scaffolder—not a replacement for engineering review, a UVM simulator, or formal sign-off. Generated SystemVerilog must be reviewed and compiled in your target verification environment.

---

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Architecture and workflow images](#architecture-and-workflow-images)
- [Generated files](#generated-files)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [CLI reference](#cli-reference)
- [Included FIFO example](#included-fifo-example)
- [Testing and validation](#testing-and-validation)
- [Current scope and limitations](#current-scope-and-limitations)
- [Repository layout](#repository-layout)
- [Roadmap](#roadmap)

## What it does

Given an RTL module, SV-GenVerify:

1. **Parses the RTL interface** using pyslang and extracts the selected module name, parameters, ports, directions, data types, widths, and heuristic clock/reset tags.
2. **Uses the design specification** (if supplied) as context for generating protocol-related verification logic.
3. **Calls a local Ollama model** to generate two structured blocks: driver-body statements and SVA assertions.
4. **Renders UVM/SystemVerilog templates** using Jinja2 to create an interface, sequence item, driver, monitor, and package/testbench top containing the agent, environment, sequence, and test scaffolding.

The intent is to reduce repetitive UVM setup and provide a useful starting point for verification—not to infer every design requirement or prove the DUT correct automatically.

## How it works

```text
 RTL source (.v / .sv)                 Design specification (.md)
          |                                        |
          v                                        |
   pyslang parser                                  |
   module / ports / parameters                     |
          |                                        |
          +------------ parsed ModuleSpec --------+
                               |
                               v
                    Local Ollama model
                  (Pydantic JSON schema)
                               |
                   driver statements + SVA
                               |
                               v
                    Jinja2 template renderer
                               |
                               v
                 Five generated SystemVerilog files
                               |
                 Review / compile / simulate externally
```

## Architecture and workflow images

### Architecture and execution flow

![SV-GenVerify architecture and execution flow](docs/images/architecture-flow.png)

### Internal workflow

![SV-GenVerify internal workflow](docs/images/workflow-infographic.png)

### CLI run and test result

The included terminal capture shows the FIFO example being processed, five output files being generated, and the Python test completing successfully.

![SV-GenVerify CLI demonstration](docs/images/cli-demo.png)

## Generated files

For an RTL module named `sync_fifo`, the generator writes:

| Generated file | Purpose |
|---|---|
| `sync_fifo_if.sv` | Interface signals and generated SVA properties |
| `sync_fifo_seq_item.sv` | UVM sequence-item transaction fields |
| `sync_fifo_driver.sv` | UVM driver and generated input-driving statements |
| `sync_fifo_monitor.sv` | UVM monitor that samples interface signals and publishes transactions |
| `tb_sync_fifo.sv` | UVM package, sequencer, agent, environment, base sequence/test, DUT wrapper and testbench top |

The names are derived from the selected RTL module name.

## Requirements

- Python **3.10 or newer**
- [Ollama](https://ollama.com/) installed locally (for LLM-assisted generation)
- A model pulled into Ollama. The default configured model is `qwen2.5-coder:7b`.
- A UVM-capable simulator/library for compiling and running the generated UVM environment (for example, a licensed commercial simulator with UVM support, or another compatible setup).

The parser and template renderer can run without a simulator. The `--no-llm` option can generate a deterministic skeleton without making an Ollama request.

## Installation

Clone the repository and enter its directory:

```bash
git clone https://github.com/venkatsrmeec/sv-genverify.git
cd sv-genverify
```

Create and activate a virtual environment.

**Windows Command Prompt:**

```bat
python -m venv .venv
.venv\Scripts\activate
```

**PowerShell:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project in editable mode:

```bash
python -m pip install --upgrade pip
pip install -e .
```

Install the test dependency:

```bash
pip install pytest
```

For LLM-assisted generation, ensure Ollama is installed and its local service is running, then pull the default model:

```bash
ollama pull qwen2.5-coder:7b
ollama list
```

If you prefer another locally available model, pass its exact Ollama tag with `--model`.

## Quick start

The repository includes a synchronous FIFO RTL example and a matching Markdown specification. From the repository root, run:

```bash
sv-genverify examples/fifo.sv --spec examples/fifo_spec.md --out generated_tb
```

The command parses `sync_fifo`, requests driver/SVA blocks from the local Ollama model, and writes five SystemVerilog files into `generated_tb/`.

You do **not** have to copy every design into `examples/`. Pass the RTL file's path directly to the command. For example:

```bash
sv-genverify C:\projects\uart_tx.sv --spec C:\projects\uart_tx_spec.md --out C:\projects\uart_tx_generated
```

A specification is optional. Without `--spec`, the LLM receives a generic synchronous-protocol context, which may not describe your DUT accurately. For meaningful protocol assertions, provide a clear specification of reset behavior, handshakes, legal/illegal operations, timing assumptions, and expected responses.

### Skeleton-only mode (no Ollama request)

```bash
sv-genverify examples/fifo.sv --no-llm --out generated_tb
```

This still parses the RTL and renders the template-based environment, but inserts a placeholder SVA comment and deterministic input assignments. It does not generate protocol-aware assertions.

## CLI reference

```text
sv-genverify RTL_FILE [OPTIONS]
```

| Argument / option | Description | Default |
|---|---|---|
| `RTL_FILE` | Required path to a Verilog/SystemVerilog source file | — |
| `--spec`, `-s` | Optional Markdown/text design specification | None |
| `--top`, `-t` | Top-level module to select when the source contains multiple candidates | Auto-selected |
| `--out`, `-o` | Output directory for generated files | `generated_tb` |
| `--model`, `-m` | Local Ollama model tag | `qwen2.5-coder:7b` |
| `--no-llm` | Skip Ollama and generate a deterministic skeleton | Off |

View the installed command's help:

```bash
sv-genverify --help
sv-genverify generate --help
```

## Included FIFO example

The sample RTL is `examples/fifo.sv`. It declares:

- Module: `sync_fifo`
- Parameters: `DATA_WIDTH = 32`, `DEPTH = 16`
- Clock/reset: `clk`, active-low `rst_n`
- Write interface: `wr_en`, `wr_data`, `full`
- Read interface: `rd_en`, `rd_data`, `empty`

The companion `examples/fifo_spec.md` states the key safety rules:

- Do not assert `wr_en` while `full` is high (avoid overflow).
- Do not assert `rd_en` while `empty` is high (avoid underflow).

These rules provide context for the generated FIFO SVA. The example RTL intentionally omits internal FIFO implementation logic; it is an interface/parser example, not a functional FIFO DUT.

## Testing and validation

Run the included Python test from the repository root:

```bash
pytest -q
```

The current test checks that the FIFO interface is parsed, that five files are rendered, and that expected output files exist. The recorded run in the supplied project session completed with **1 test passed**.

A passing pytest result confirms the tested Python parse/render pipeline. It does **not** establish that the generated UVM code compiles, that assertions match all design corner cases, or that the DUT passes simulation. For sign-off, compile the generated files with your simulator and UVM library, connect the actual DUT, add meaningful sequences/checkers, and run directed plus constrained-random tests.

## Current scope and limitations

- **UVM scaffolding:** The current templates create a sequence item, driver, monitor, sequencer, agent, environment, base sequence, base test, interface, and top-level wrapper.
- **LLM-generated logic:** Ollama is asked for driver-body statements and SVA assertion text. Treat both as suggestions requiring review against the actual protocol.
- **Parser scope:** pyslang is used for SystemVerilog parsing/elaboration and interface metadata extraction. Clock/reset identification currently uses signal-name heuristics such as `clk`, `clock`, `rst`, and `reset`.
- **Parameter handling:** The parser extracts parameter metadata, but generated signal declarations and parameterized virtual-interface handling may need refinement for designs beyond the included example.
- **No integrated simulator run:** The current CLI does not compile or simulate the generated testbench. A UVM-capable simulator and its UVM library are external requirements.
- **Lint module:** A `linter.py` module exists for collecting pyslang syntax-tree diagnostics, but the current CLI generation command does not invoke it as a complete generated-UVM validation stage.
- **No scoreboard/coverage yet:** The current templates do not generate a scoreboard, reference model, functional coverage model, or protocol-specific reusable agents.

Always inspect generated SystemVerilog before using it in a verification sign-off flow. In particular, confirm reset semantics, clocking, signal directions, handshake timing, assertion disable conditions, and whether the generated driver is allowed to drive each input.

## Repository layout

```text
sv-genverify/
├── docs/
│   └── images/
│       ├── architecture-flow.png
│       ├── workflow-infographic.png
│       └── cli-demo.png
├── examples/
│   ├── fifo.sv
│   └── fifo_spec.md
├── src/
│   └── sv_genverify/
│       ├── __init__.py
│       ├── cli.py
│       ├── generator.py
│       ├── linter.py
│       ├── llm_engine.py
│       ├── parser.py
│       └── templates/
│           ├── agent_and_top.sv.j2
│           ├── driver.sv.j2
│           ├── interface.sv.j2
│           ├── monitor.sv.j2
│           └── seq_item.sv.j2
├── tests/
│   └── test_pipeline.py
├── .gitignore
├── pyproject.toml
└── README.md
```

## Roadmap

Potential next steps for the project:

- Add a UVM scoreboard and reference-model template.
- Generate functional coverage (`covergroup` / `coverpoint`) from design requirements.
- Add protocol presets (for example, APB or AXI4-Lite) and reusable agents.
- Improve parameterized interface and virtual-interface support.
- Add automated compile/simulation hooks for supported tools.
- Add continuous integration to run pytest on each push or pull request.
- Expand tests for multiple modules, parameterized ports, parser diagnostics, and malformed LLM responses.

---

## License

This project is licensed under the MIT License.

See the repository's [LICENSE](../LICENSE) file for the full license text.
