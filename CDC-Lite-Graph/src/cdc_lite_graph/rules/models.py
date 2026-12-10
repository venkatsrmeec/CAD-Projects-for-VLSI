from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class Finding:
    rule_id: str
    severity: str
    message: str
    source_node: str
    sink_node: str
    path: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)
