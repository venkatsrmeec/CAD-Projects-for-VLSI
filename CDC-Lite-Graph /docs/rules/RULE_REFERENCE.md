# Structural Rule Reference (`cdc-lite-graph`)

## `CDC-001` ? Insufficient CDC Synchronizer Stages (`ERROR`)
- **Condition**: A signal crosses between two asynchronous clock groups (`src_group != dst_group`) and enters combinational logic, a third clock domain, or a primary output port before passing through at least `min_sync_stages` (default: `2`) cascaded flip-flops in the destination clock domain.
- **Sample**: `samples/cdc_basic.v` + `samples/cdc_basic_constraints.yaml` (`sig_b_unsync` fails; `sig_b_sync` passes).

## `CDC-002` ? Reconvergent CDC Paths (`WARNING`)
- **Condition**: Two or more signals originating from the same source clock domain cross through independent synchronizer chains into the same destination clock domain and subsequently merge into a downstream combinational cell (e.g., `AND`, `OR`, `XOR`, `MUX`). Independent synchronizer jitter can cause transient glitching or coherency failures.
- **Sample**: `samples/cdc_reconv.v` + `samples/cdc_reconv_constraints.yaml`.

## `RDC-001` ? Cross-Domain Asynchronous Reset (`ERROR`)
- **Condition**: A flip-flop clocked by clock domain `X` is asynchronously reset by a reset signal belonging to a different clock group `Y`. Asynchronous reset de-assertion relative to clock `X` can violate recovery/removal timing and induce metastability.
- **Sample**: `samples/rdc_mismatch.v` + `samples/rdc_mismatch_constraints.yaml` (`ff_cross_rst`).

## `RDC-002` ? Intra-Domain Reset Domain Crossing (`WARNING`)
- **Condition**: Two flip-flops share the same clock domain, but the source flip-flop is governed by asynchronous reset `R1` while the destination flip-flop is governed by a different asynchronous reset `R2`.
- **Sample**: `samples/rdc_mismatch.v` + `samples/rdc_mismatch_constraints.yaml` (`ff_src_rst1 -> ff_dst_rst2`).
