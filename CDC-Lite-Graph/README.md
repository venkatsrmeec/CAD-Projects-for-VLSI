# cdc-lite-graph

**Structural Clock-Domain Crossing (CDC) and Reset-Domain Crossing (RDC)
analysis for RTL designs.**

A lightweight, graph-based static analysis workflow built with Python,
Yosys and NetworkX.

| Project overview                                      | Graph / interface view                                                 |
|-------------------------------------------------------|------------------------------------------------------------------------|
| ![cdc-lite-graph overview](Images/CDC%20lite%201.png) | ![cdc-lite-graph architecture or interface](Images/CDC%20lite%202.png) |

**Representative analysis output**

<figure>
<img src="Images/Output.jpeg" alt="Analysis output" />
<figcaption aria-hidden="true">Analysis output</figcaption>
</figure>

------------------------------------------------------------------------

## Overview

`cdc-lite-graph` converts a Verilog RTL design into a Yosys JSON
netlist, constructs a directed dependency graph, annotates sequential
elements with clock/reset-domain metadata, and evaluates structural
CDC/RDC rules.

It provides a command-line interface, an interactive Tkinter graph
viewer, terminal findings and SARIF 2.1.0 report export for CI
workflows.

## Analysis flow

``` text
Verilog RTL + YAML constraints
             |
             v
      Yosys elaboration
   read_verilog -> proc -> opt
             |
             v
       Yosys JSON netlist
             |
             v
   NetworkX directed graph
             |
             v
     Clock/reset annotation
             |
             v
       Structural checks
       |       |       |
      CDC     RDC    Reconvergence
             |
             v
    Terminal report / SARIF
       /             \
   CLI output     GitHub CI
```

## Supported structural checks

| Rule      | Severity | Check                                                                                                                                                                                                              |
|-----------|----------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `CDC-001` | Error    | Flags crossings between asynchronous clock groups that reach downstream logic, another clock domain or an output without the configured minimum number of destination-domain synchronizer flip-flops (default: 2). |
| `CDC-002` | Warning  | Flags independently synchronized paths from the same source clock domain that reconverge in downstream combinational logic.                                                                                        |
| `RDC-001` | Error    | Flags a sequential element whose asynchronous reset is associated with a different clock group from its clock domain.                                                                                              |
| `RDC-002` | Warning  | Flags directly connected flip-flops in the same clock domain that use different asynchronous reset signals.                                                                                                        |

See [`docs/rules/RULE_REFERENCE.md`](docs/rules/RULE_REFERENCE.md) for
rule conditions and sample designs.

## Requirements

- Python 3.10+
- [Yosys](https://yosyshq.net/yosys/) available on `PATH`
- Python packages: `networkx`, `PyYAML`, `jsonschema`
- `pytest` and `pytest-cov` for the test suite
- Tkinter for the desktop GUI (normally included with standard Python
  distributions; some Linux distributions package it separately)

## Installation

Install Yosys using the package manager for your platform, or use the
[OSS CAD Suite](https://github.com/YosysHQ/oss-cad-suite-build)
distribution and ensure the Yosys executable is on `PATH`.

**Ubuntu / Debian**

``` bash
sudo apt-get update
sudo apt-get install -y yosys python3 python3-venv
```

**macOS (Homebrew)**

``` bash
brew install yosys python
```

**Windows**

Install Python 3.10+ and Yosys through OSS CAD Suite. Add the OSS CAD
Suite `bin` directory to `PATH`, then open a new PowerShell session. The
repository includes `launch-gui.bat` as a convenience launcher for the
bundled Windows toolchain layout.

Create an environment and install dependencies:

**Linux / macOS**

``` bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install networkx pyyaml jsonschema pytest pytest-cov
```

**Windows PowerShell**

``` powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install networkx pyyaml jsonschema pytest pytest-cov
```

## Run an analysis

Run commands from the repository root.

**Linux / macOS**

``` bash
PYTHONPATH=src python -m cdc_lite_graph.cli \
  samples/cdc_basic.v \
  -c examples/cdc_basic_constraints.yaml \
  --sarif build/cdc_basic.sarif
```

**Windows PowerShell**

``` powershell
$env:PYTHONPATH = "src"
python -m cdc_lite_graph.cli samples/cdc_basic.v `
  -c examples/cdc_basic_constraints.yaml `
  --sarif build/cdc_basic.sarif
```

The CLI prints a summary of findings. The optional `--sarif` argument
writes a SARIF 2.1.0 report to the specified path. The command exits
with status `1` when an error-severity finding is present; otherwise it
exits with status `0`.

To analyze another design, supply its `.v` or `.sv` file and matching
constraints file. A Yosys JSON netlist can also be supplied directly.

## Desktop graph viewer

Set `PYTHONPATH=src` in the shell, then run:

``` bash
python -m cdc_lite_graph.gui
```

On Windows, `launch-gui.bat` is provided as a convenience launcher. The
GUI allows you to select RTL and constraints, run analysis, inspect the
dependency graph and finding paths, and export SARIF.

## Constraints

Clock and reset metadata are supplied through YAML. Clock entries
identify a clock name, RTL port and optional clock group; reset entries
identify a reset port, associated clock and polarity.

Example:

``` yaml
clocks:
  - name: clk_a
    port: clk_a
    group: grp_a
    period_ns: 10.0
  - name: clk_b
    port: clk_b
    group: grp_b
    period_ns: 5.0

resets:
  - name: rst_a
    port: rst_a
    clock: clk_a
    polarity: active_low
```

The loader validates the configuration against the project’s JSON
Schema. See the YAML files under [`examples/`](examples/) and
[`samples/`](samples/).

## Output results

The following screenshots document representative application and
analysis outputs.

| Result 1                           | Result 2                           | Result 3                           |
|------------------------------------|------------------------------------|------------------------------------|
| ![Output 1](Images/Output1.jpeg)   | ![Output 2](Images/Output2.jpeg)   | ![Output 3](Images/Output3.jpeg)   |
| Result 4                           | Result 5                           | Result 6                           |
| ![Output 4](Images/Output4.jpeg)   | ![Output 5](Images/Output5.jpeg)   | ![Output 6](Images/Output6.jpeg)   |
| Result 7                           | Result 8                           | Result 9                           |
| ![Output 7](Images/Output7.jpeg)   | ![Output 8](Images/Output8.jpeg)   | ![Output 9](Images/Output9.jpeg)   |
| Result 10                          | Result 11                          | Result 12                          |
| ![Output 10](Images/Output10.jpeg) | ![Output 11](Images/Output11.jpeg) | ![Output 12](Images/Output12.jpeg) |

## Tests

Run the unit and integration tests from the repository root:

``` bash
PYTHONPATH=src python -m pytest -v
```

For coverage:

``` bash
PYTHONPATH=src python -m pytest -v --cov=cdc_lite_graph --cov-report=term-missing
```

The unit tests exercise rule functions using small in-memory NetworkX
graphs. Integration tests run the analysis flow against the included RTL
fixtures and check the generated findings and SARIF structure.
Integration tests require Yosys.

## Repository layout

``` text
cdc-lite-graph/
├── .github/workflows/   # CI workflow
├── docs/rules/          # Rule reference
├── examples/            # Constraint examples
├── Images/              # README and result screenshots
├── samples/             # RTL fixtures and constraints
├── src/cdc_lite_graph/
│   ├── constraints/     # Constraint loading and validation
│   ├── graph/           # Netlist-to-graph construction
│   ├── report/          # Terminal and SARIF reporting
│   ├── rules/           # CDC/RDC rule implementations
│   ├── cli.py
│   └── gui.py
├── tests/
│   ├── designs/
│   ├── integration/
│   └── unit/
├── tools/
├── launch-gui.bat
└── pyproject.toml
```

## Scope and limitations

This project performs **structural static analysis** on the netlist
representation and metadata available to it. Results depend on the
elaborated netlist and the accuracy/completeness of the supplied clock
and reset constraints.

It is not a substitute for simulation, formal verification,
protocol-specific CDC analysis, physical timing analysis, metastability
characterization, or sign-off using a qualified implementation flow. A
clean report must not be interpreted as proof that a design is free of
CDC/RDC defects.

## Independence and disclaimer

`cdc-lite-graph` is an independent project. It is not affiliated with,
endorsed by, or associated with any commercial EDA vendor. Third-party
tools and libraries remain subject to their respective licenses and
trademarks.

The project is provided as an engineering aid, without warranty. Users
are responsible for validating findings and reviewing the suitability of
the tool for their design flow.

## License

See [`LICENSE`](LICENSE) for the license applicable to this repository.
Third-party dependencies and tools retain their own licenses.
