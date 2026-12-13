"""Concrete parse tree; leaves preserve original lexer tokens and positions."""
from dataclasses import dataclass, field

@dataclass
class Node:
    name: str
    children: list = field(default_factory=list)
    token: tuple = None

    def pretty(self, depth=0):
        lines = ['  ' * depth + self.name]
        for child in self.children:
            lines.append(child.pretty(depth + 1))
        return '\n'.join(lines)

    def __str__(self):
        return self.pretty()

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()
