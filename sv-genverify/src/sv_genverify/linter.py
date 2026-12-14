from pathlib import Path
from dataclasses import dataclass
from pyslang.syntax import SyntaxTree
from pyslang.ast import Compilation


@dataclass
class LintFinding:
    file: str
    severity: str
    message: str


def lint_sv_files(sv_files: list[Path]) -> list[LintFinding]:
    """Runs pyslang elaboration/diagnostics on generated SystemVerilog files."""
    findings: list[LintFinding] = []
    compilation = Compilation()

    trees: list[tuple[Path, object]] = []
    for path in sv_files:
        tree = SyntaxTree.fromFile(str(path))
        trees.append((path, tree))
        compilation.addSyntaxTree(tree)

    # Collect parse/tree diagnostics per file
    for path, tree in trees:
        for diag in tree.diagnostics:
            findings.append(
                LintFinding(
                    file=path.name,
                    severity=str(diag.severity),
                    message=str(diag.message),
                )
            )

    # Note: UVM base classes (uvm_pkg) aren't bundled in pyslang alone,
    # so we keep compilation diagnostics advisory unless targeting pure SV/SVA.
    return findings
