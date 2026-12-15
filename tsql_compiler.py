# tsql_compiler.py
import re
from typing import List, Optional
from tsql_ast_nodes import SelectStatementNode, IdentifierNode, TableSourceNode, JoinNode

class TSqlAstCompiler:
    """
    ZERO-DEPENDENCY AST LEXER AND TREE BUILDER
    Compiles raw T-SQL strings into formal token tree objects.
    """
    @classmethod
    def compile_tree(cls, raw_sql: str) -> SelectStatementNode:
        """
        Parses clean T-SQL statements into a structured node hierarchy.
        """
        # Standardize spacing right away
        normalized_sql = re.sub(r'\s+', ' ', raw_sql).strip()
        ast = SelectStatementNode()
        
        # 1. Parse SELECT Projection List
        select_match = re.search(r'SELECT\s+(.*?)\s+FROM', normalized_sql, re.IGNORECASE)
        if select_match:
            raw_fields = select_match.group(1).split(',')
            for field in raw_fields:
                field = field.strip()
                
                # Check for aggregate function wrapping like COUNT(t1.DocEntry)
                func_match = re.match(r'(\w+\()(\w+)\.(\w+)(\))', field, re.IGNORECASE)
                if func_match:
                    # Strip out the function wrappers to get clean name attributes
                    prefix_str = func_match.group(2)
                    name_str = f"{func_match.group(1)}{func_match.group(2)}.{func_match.group(3)}{func_match.group(4)}"
                    ast.projection_list.append(IdentifierNode(name=name_str, prefix=prefix_str))
                elif '.' in field:
                    parts = field.split('.')
                    ast.projection_list.append(IdentifierNode(name=parts[1], prefix=parts[0]))
                else:
                    ast.projection_list.append(IdentifierNode(name=field))

        # 2. Parse Primary FROM Table
        from_match = re.search(r'FROM\s+(\w+)(?:\s+(?:AS\s+)?(\w+))?', normalized_sql, re.IGNORECASE)
        if from_match:
            table_name = from_match.group(1)
            alias = from_match.group(2) if from_match.group(2) else None
            if alias and alias.upper() in ["JOIN", "INNER", "LEFT", "RIGHT", "WHERE", "GROUP", "ORDER"]:
                alias = None
            ast.from_table = TableSourceNode(table_name, alias)

        # 3. Parse explicit JOIN nodes
        join_matches = re.finditer(r'(INNER|LEFT|RIGHT)?\s*JOIN\s+(\w+)(?:\s+(?:AS\s+)?(\w+))?\s+ON\s+(.*?)(?=\s+(?:INNER|LEFT|RIGHT|WHERE|GROUP|ORDER|$))', normalized_sql, re.IGNORECASE)
        for match in join_matches:
            j_type = match.group(1) if match.group(1) else "INNER"
            j_table = match.group(2)
            j_alias = match.group(3) if match.group(3) else None
            j_cond = match.group(4)
            
            table_source = TableSourceNode(j_table, j_alias)
            ast.joins.append(JoinNode(join_type=j_type.upper(), table_source=table_source, condition_raw=j_cond))

        # 4. Parse WHERE clause footprint
        where_match = re.search(r'WHERE\s+(.*?)(?=\s+(?:GROUP|ORDER)|$)', normalized_sql, re.IGNORECASE)
        if where_match:
            ast.where_clause_raw = where_match.group(1).strip()

        # 5. Parse GROUP BY clause footprint
        group_match = re.search(r'GROUP\s+BY\s+(.*?)(?=\s+ORDER|$)', normalized_sql, re.IGNORECASE)
        if group_match:
            ast.group_by_raw = group_match.group(1).strip()

        # 6. Parse ORDER BY clause footprint
        order_match = re.search(r'ORDER\s+BY\s+(.*?)$', normalized_sql, re.IGNORECASE)
        if order_match:
            ast.order_by_raw = order_match.group(1).strip()

        return ast

    @staticmethod
    def audit_ast_compliance(ast: SelectStatementNode) -> List[str]:
        """Validates pipeline rules directly on structural nodes."""
        anomalies = []
        for node in ast.projection_list:
            if not node.prefix:
                anomalies.append(f"[AST WARNING] Unaliased reference node: '{node.name}'. All fields must be explicitly prefixed.")
        if not ast.joins and ast.from_table and ast.from_table.alias != 't0':
            anomalies.append(f"[AST WARNING] Non-compliant short-circuit table alias: '{ast.from_table.alias}'. Expected 't0'.")
        return anomalies
