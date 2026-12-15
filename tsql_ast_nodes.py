# tsql_ast_nodes.py
from typing import List, Dict, Optional, Any

class AstNode:
    """Base class for all T-SQL structural tree nodes."""
    def to_dict(self) -> Dict[str, Any]:
        raise NotImplementedError

class IdentifierNode(AstNode):
    """Represents a column, table, or alias string."""
    def __init__(self, name: str, prefix: Optional[str] = None):
        self.name = name
        self.prefix = prefix  # e.g., 't0' from 't0.DocEntry'

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "Identifier", "prefix": self.prefix, "name": self.name}
    
    def __repr__(self) -> str:
        return f"{self.prefix}.{self.name}" if self.prefix else self.name

class TableSourceNode(AstNode):
    """Represents an item in the FROM or JOIN clause."""
    def __init__(self, table_name: str, alias: Optional[str] = None):
        self.table_name = table_name
        self.alias = alias

    def to_dict(self) -> Dict[str, Any]:
        return {"type": "TableSource", "table_name": self.table_name, "alias": self.alias}

class JoinNode(AstNode):
    """Represents an explicit JOIN relationship."""
    def __init__(self, join_type: str, table_source: TableSourceNode, condition_raw: str):
        self.join_type = join_type  # INNER, LEFT, OUTER
        self.table_source = table_source
        self.condition_raw = condition_raw

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "JoinClause",
            "join_type": self.join_type,
            "source": self.table_source.to_dict(),
            "condition": self.condition_raw
        }

class SelectStatementNode(AstNode):
    """Root query scope capturing structural features of the T-SQL tree."""
    def __init__(self):
        self.projection_list: List[IdentifierNode] = []
        self.from_table: Optional[TableSourceNode] = None
        self.joins: List[JoinNode] = []
        self.where_clause_raw: Optional[str] = None
        self.group_by_raw: Optional[str] = None
        self.order_by_raw: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": "SelectStatement",
            "select": [p.to_dict() for p in self.projection_list],
            "from": self.from_table.to_dict() if self.from_table else None,
            "joins": [j.to_dict() for j in self.joins],
            "where": self.where_clause_raw,
            "group_by": self.group_by_raw,
            "order_by": self.order_by_raw,
        }
