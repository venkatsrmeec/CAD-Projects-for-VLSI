import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import networkx as nx

from cdc_lite_graph.cli import run_analysis
from cdc_lite_graph.rules.models import Finding
from cdc_lite_graph.report.reporters import write_sarif_report

DOMAIN_PALETTE = [
    "#2563EB",
    "#059669",
    "#7C3AED",
    "#D97706",
    "#0891B2",
]


class CDCLiteGraphApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("cdc-lite-graph — Structural CDC & RDC Visual Analyzer")
        self.geometry("1240x780")
        self.minsize(1000, 650)

        self.graph: Optional[nx.DiGraph] = None
        self.findings: List[Finding] = []
        self.top_module: str = ""
        self.node_positions: Dict[str, Tuple[float, float]] = {}
        self.highlighted_edges: set[Tuple[str, str]] = set()
        self.highlighted_nodes: set[str] = set()
        self.drag_node: Optional[str] = None

        self._build_ui()

    def _build_ui(self) -> None:
        ctrl = ttk.Frame(self, padding=10)
        ctrl.pack(fill=tk.X)

        ttk.Label(ctrl, text="RTL / Netlist:").grid(row=0, column=0, sticky=tk.W, padx=(0, 4))
        self.rtl_var = tk.StringVar(value="tests/designs/cdc_basic.v")
        ttk.Entry(ctrl, textvariable=self.rtl_var, width=36).grid(row=0, column=1, padx=4)
        ttk.Button(ctrl, text="Browse...", command=self._browse_rtl).grid(row=0, column=2, padx=4)

        ttk.Label(ctrl, text="Constraints:").grid(row=0, column=3, sticky=tk.W, padx=(12, 4))
        self.cst_var = tk.StringVar(value="examples/cdc_basic_constraints.yaml")
        ttk.Entry(ctrl, textvariable=self.cst_var, width=36).grid(row=0, column=4, padx=4)
        ttk.Button(ctrl, text="Browse...", command=self._browse_cst).grid(row=0, column=5, padx=4)

        ttk.Label(ctrl, text="Top Module:").grid(row=0, column=6, sticky=tk.W, padx=(12, 4))
        self.top_var = tk.StringVar(value="")
        ttk.Entry(ctrl, textvariable=self.top_var, width=16).grid(row=0, column=7, padx=4)

        ttk.Button(ctrl, text="Run Analysis", command=self._run).grid(row=0, column=8, padx=(12, 4))
        ttk.Button(ctrl, text="Export SARIF", command=self._export_sarif).grid(row=0, column=9, padx=4)

        pane = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        left_frame = ttk.LabelFrame(pane, text="Dependency Graph View (Drag nodes to rearrange)", padding=6)
        pane.add(left_frame, weight=3)

        self.canvas = tk.Canvas(left_frame, bg="#0F172A", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Configure>", lambda e: self._redraw_graph())

        self.legend_lbl = ttk.Label(
            left_frame,
            text="Legend:  [Oval] Flip-Flop   [Box] Port   [Diamond] Comb Logic   |   Red Edge = Violation Path",
        )
        self.legend_lbl.pack(anchor=tk.W, pady=(4, 0))

        right_frame = ttk.Frame(pane, padding=4)
        pane.add(right_frame, weight=2)

        self.status_var = tk.StringVar(value="Ready. Click 'Run Analysis' to inspect design.")
        ttk.Label(right_frame, textvariable=self.status_var, font=("Segoe UI", 10, "bold")).pack(
            anchor=tk.W, pady=(0, 6)
        )

        cols = ("rule", "severity", "summary")
        self.tree = ttk.Treeview(right_frame, columns=cols, show="headings", height=10)
        self.tree.heading("rule", text="Rule")
        self.tree.heading("severity", text="Severity")
        self.tree.heading("summary", text="Finding Summary")
        self.tree.column("rule", width=70, anchor=tk.W)
        self.tree.column("severity", width=75, anchor=tk.W)
        self.tree.column("summary", width=290, anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_finding_select)

        ttk.Label(right_frame, text="Path & Node Inspector:", font=("Segoe UI", 9, "bold")).pack(
            anchor=tk.W, pady=(8, 2)
        )
        self.detail_text = tk.Text(right_frame, height=12, wrap=tk.WORD, bg="#1E293B", fg="#F8FAFC", padx=8, pady=8)
        self.detail_text.pack(fill=tk.BOTH, expand=True)

    def _browse_rtl(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Verilog / Yosys JSON", "*.v *.sv *.json"), ("All Files", "*.*")]
        )
        if path:
            self.rtl_var.set(path)

    def _browse_cst(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("YAML / JSON Constraints", "*.yaml *.yml *.json"), ("All Files", "*.*")]
        )
        if path:
            self.cst_var.set(path)

    def _run(self) -> None:
        rtl = self.rtl_var.get().strip()
        cst = self.cst_var.get().strip()
        top = self.top_var.get().strip() or None

        try:
            g, findings, resolved_top = run_analysis(rtl, cst, top_module=top)
        except Exception as exc:
            messagebox.showerror("Analysis Error", str(exc))
            return

        self.graph = g
        self.findings = findings
        self.top_module = resolved_top
        self.highlighted_edges.clear()
        self.highlighted_nodes.clear()

        for f in findings:
            self.highlighted_nodes.update(f.path)
            for i in range(len(f.path) - 1):
                self.highlighted_edges.add((f.path[i], f.path[i + 1]))

        self.tree.delete(*self.tree.get_children())
        for idx, f in enumerate(findings):
            self.tree.insert("", tk.END, iid=str(idx), values=(f.rule_id, f.severity.upper(), f.message))

        if not findings:
            self.status_var.set(f"Top: {resolved_top} — PASS (0 violations)")
            self._set_detail("No structural CDC or RDC violations detected.")
        else:
            self.status_var.set(f"Top: {resolved_top} — {len(findings)} Finding(s) Detected")
            self._set_detail("Select a finding above to inspect its full signal path and domain metadata.")

        self._compute_layout()
        self._redraw_graph()

    def _compute_layout(self) -> None:
        self.node_positions.clear()
        if not self.graph or self.graph.number_of_nodes() == 0:
            return

        w = max(self.canvas.winfo_width(), 640)
        h = max(self.canvas.winfo_height(), 460)

        layers: Dict[str, int] = {}
        nodes_iter = nx.topological_sort(self.graph) if nx.is_directed_acyclic_graph(self.graph) else self.graph.nodes()
        for n in nodes_iter:
            preds = list(self.graph.predecessors(n))
            layers[n] = max((layers.get(p, 0) + 1 for p in preds), default=0)

        by_layer: Dict[int, List[str]] = {}
        for n, lyr in layers.items():
            by_layer.setdefault(lyr, []).append(n)

        max_layer = max(by_layer.keys(), default=0)
        x_margin, y_margin = 110, 80
        usable_w = max(w - 2 * x_margin, 200)
        usable_h = max(h - 2 * y_margin, 200)

        for lyr, nodes in by_layer.items():
            x = x_margin + (usable_w * lyr / max(max_layer, 1)) if max_layer > 0 else w / 2
            for idx, n in enumerate(nodes):
                y = y_margin + (usable_h * (idx + 0.5) / len(nodes))
                self.node_positions[n] = (x, y)

    def _redraw_graph(self) -> None:
        self.canvas.delete("all")
        if not self.graph or not self.node_positions:
            return

        domains = sorted({d.get("clock_domain") for _, d in self.graph.nodes(data=True) if d.get("clock_domain")})
        dom_color = {dom: DOMAIN_PALETTE[i % len(DOMAIN_PALETTE)] for i, dom in enumerate(domains)}

        for u, v, edata in self.graph.edges(data=True):
            if u not in self.node_positions or v not in self.node_positions:
                continue
            x1, y1 = self.node_positions[u]
            x2, y2 = self.node_positions[v]
            is_bad = (u, v) in self.highlighted_edges
            color = "#EF4444" if is_bad else "#64748B"
            width = 3.0 if is_bad else 1.8

            self.canvas.create_line(x1, y1, x2, y2, fill=color, width=width, arrow=tk.LAST, arrowshape=(10, 12, 4))
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 10
            net_lbl = edata.get("net_name", "")
            if net_lbl:
                self.canvas.create_text(mx, my, text=net_lbl, fill="#CBD5E1", font=("Consolas", 8))

        for n, ndata in self.graph.nodes(data=True):
            if n not in self.node_positions:
                continue
            x, y = self.node_positions[n]
            kind = ndata.get("kind", "")
            dom = ndata.get("clock_domain")
            fill = dom_color.get(dom, "#475569")
            outline = "#F87171" if n in self.highlighted_nodes else "#E2E8F0"
            owidth = 3 if n in self.highlighted_nodes else 1.5

            rx, ry = 54, 22
            if kind == "comb":
                pts = [x, y - ry - 4, x + rx, y, x, y + ry + 4, x - rx, y]
                self.canvas.create_polygon(pts, fill="#334155", outline=outline, width=owidth)
            elif kind == "ff":
                self.canvas.create_oval(x - rx, y - ry, x + rx, y + ry, fill=fill, outline=outline, width=owidth)
            else:
                self.canvas.create_rectangle(x - rx, y - ry, x + rx, y + ry, fill=fill, outline=outline, width=owidth)

            lbl = ndata.get("label", n)
            sub = f"[{dom}]" if dom else f"[{kind}]"
            self.canvas.create_text(x, y - 5, text=lbl, fill="#FFFFFF", font=("Segoe UI", 9, "bold"))
            self.canvas.create_text(x, y + 9, text=sub, fill="#E2E8F0", font=("Consolas", 8))

    def _on_canvas_press(self, event: tk.Event) -> None:
        self.drag_node = None
        for n, (x, y) in self.node_positions.items():
            if abs(event.x - x) <= 55 and abs(event.y - y) <= 25:
                self.drag_node = n
                ndata = self.graph.nodes[n]
                info = [
                    f"Node ID      : {n}",
                    f"Kind         : {ndata.get('kind')}",
                    f"Label        : {ndata.get('label')}",
                    f"Clock Domain : {ndata.get('clock_domain')}",
                    f"Clock Group  : {ndata.get('clock_group')}",
                    f"Reset Signal : {ndata.get('reset_name')} (domain: {ndata.get('reset_domain')})",
                    f"RTL Source   : {ndata.get('src')}",
                ]
                self._set_detail("\n".join(info))
                break

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if self.drag_node:
            self.node_positions[self.drag_node] = (float(event.x), float(event.y))
            self._redraw_graph()

    def _on_canvas_release(self, _event: tk.Event) -> None:
        self.drag_node = None

    def _on_finding_select(self, _event: tk.Event) -> None:
        sel = self.tree.selection()
        if not sel:
            return
        f = self.findings[int(sel[0])]
        self.highlighted_nodes = set(f.path)
        self.highlighted_edges = {(f.path[i], f.path[i + 1]) for i in range(len(f.path) - 1)}
        self._redraw_graph()

        lines = [
            f"Rule ID   : {f.rule_id} ({f.severity.upper()})",
            f"Message   : {f.message}",
            f"Source    : {f.source_node}",
            f"Sink      : {f.sink_node}",
            f"Path      : {' -> '.join(f.path)}",
            f"Details   : {f.details}",
        ]
        self._set_detail("\n".join(lines))

    def _set_detail(self, text: str) -> None:
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert(tk.END, text)

    def _export_sarif(self) -> None:
        if self.graph is None:
            messagebox.showinfo("No Results", "Run analysis first before exporting SARIF.")
            return
        out = filedialog.asksaveasfilename(
            defaultextension=".sarif",
            initialfile=f"{self.top_module}.sarif",
            filetypes=[("SARIF Files", "*.sarif"), ("JSON Files", "*.json")],
        )
        if out:
            write_sarif_report(out, self.top_module, self.findings, rtl_file=self.rtl_var.get())
            messagebox.showinfo("Export Complete", f"SARIF report saved to:\n{out}")


def main() -> None:
    app = CDCLiteGraphApp()
    app.mainloop()


if __name__ == "__main__":
    main()
