from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional
import yaml
import jsonschema

CONSTRAINT_SCHEMA = {
    "type": "object",
    "required": ["clocks"],
    "properties": {
        "clocks": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["name", "port"],
                "properties": {
                    "name": {"type": "string"},
                    "port": {"type": "string"},
                    "group": {"type": "string"},
                    "period_ns": {"type": "number"},
                },
            },
        },
        "resets": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "port", "clock", "polarity"],
                "properties": {
                    "name": {"type": "string"},
                    "port": {"type": "string"},
                    "clock": {"type": "string"},
                    "polarity": {"type": "string", "enum": ["active_high", "active_low"]},
                },
            },
        },
        "port_domains": {
            "type": "object",
            "additionalProperties": {"type": "string"},
        },
    },
}

@dataclass
class ClockDef:
    name: str
    port: str
    group: str
    period_ns: Optional[float] = None

@dataclass
class ResetDef:
    name: str
    port: str
    clock: str
    polarity: str

@dataclass
class DesignConstraints:
    clocks_by_port: Dict[str, ClockDef] = field(default_factory=dict)
    resets_by_port: Dict[str, ResetDef] = field(default_factory=dict)
    port_domains: Dict[str, str] = field(default_factory=dict)

def load_constraints(path: str | Path) -> DesignConstraints:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    jsonschema.validate(instance=raw, schema=CONSTRAINT_SCHEMA)

    clocks = {}
    for c in raw.get("clocks", []):
        cdef = ClockDef(
            name=c["name"],
            port=c["port"],
            group=c.get("group", c["name"]),
            period_ns=c.get("period_ns"),
        )
        clocks[cdef.port] = cdef

    resets = {}
    for r in raw.get("resets", []):
        rdef = ResetDef(
            name=r["name"],
            port=r["port"],
            clock=r["clock"],
            polarity=r["polarity"],
        )
        resets[rdef.port] = rdef

    return DesignConstraints(
        clocks_by_port=clocks,
        resets_by_port=resets,
        port_domains=raw.get("port_domains", {}),
    )
