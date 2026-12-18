"""
Phase 3 - Annotated parse tree output

Prints the Phase 2 parse tree with semantic information attached:
    * nodes that open a scope:  [scope: Student.main()]
    * identifiers:              <variable : int, Student.main(), 5:13>
"""


def annotate(tree, analyzer, extra=None):
    """Return the annotated tree as text. `extra(node)` may return a string
    (for example a type) appended to a node's line."""
    lines = []

    def walk(node, prefix, is_last, is_root):
        label = node.name

        symbol = analyzer.symbol_of(node)
        if symbol is not None:
            label += (f"  <{symbol.kind} : {symbol.data_type}, "
                      f"{symbol.scope_name}, {symbol.line}:{symbol.column}>")

        scope = analyzer.scope_of(node)
        if scope is not None:
            label += f"  [scope: {scope.name}]"

        if extra is not None:
            note = extra(node)
            if note:
                label += f"  {{{note}}}"

        if is_root:
            lines.append(label)
            child_prefix = ""
        else:
            lines.append(prefix + ("└── " if is_last else "├── ") + label)
            child_prefix = prefix + ("    " if is_last else "│   ")

        for i, child in enumerate(node.children):
            walk(child, child_prefix, i == len(node.children) - 1, False)

    walk(tree, "", True, True)
    return "\n".join(lines)
