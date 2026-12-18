import tkinter as tk
from tkinter import ttk, font
from dataclasses import dataclass, field


@dataclass
class VisualNode:
    name: str
    terminal: bool = False
    children: list = field(default_factory=list)

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()


class GraphTree(ttk.Frame):

    def __init__(self, parent):
        super().__init__(parent)

        self.tree = None
        self.annotation_provider = None
        self.zoom = 1.0
        self.simplified = True

        toolbar = ttk.Frame(self)
        toolbar.pack(fill="x", pady=8)

        self.mode_button = ttk.Button(
            toolbar, text="Full Tree", command=self.toggle_mode
        )
        self.mode_button.pack(side="left", padx=5)

        ttk.Button(
            toolbar, text="+", width=3,
            command=lambda: self.change_zoom(0.2)
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="-", width=3,
            command=lambda: self.change_zoom(-0.2)
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="Reset Zoom", command=self.reset_zoom
        ).pack(side="left", padx=3)

        ttk.Button(
            toolbar, text="Fit Tree", command=self.fit_to_window
        ).pack(side="left", padx=3)

        self.mode_label = ttk.Label(toolbar, text="Simplified View")
        self.mode_label.pack(side="right", padx=10)

        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(
            frame, bg="#0f1724", highlightthickness=0
        )

        vertical = ttk.Scrollbar(
            frame, orient="vertical", command=self.canvas.yview
        )
        horizontal = ttk.Scrollbar(
            frame, orient="horizontal", command=self.canvas.xview
        )

        self.canvas.configure(
            xscrollcommand=horizontal.set,
            yscrollcommand=vertical.set
        )

        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        self.canvas.bind(
            "<Map>",
            lambda event: self.canvas.after_idle(self.fit_to_window)
        )

    # Create a separate display tree; never change the parser's nodes.
    def create_visual_node(self, node):

        if self.simplified and node.token:
            if node.token[1] in {"LCUR", "RCUR", "SEMICOLON"}:
                return None

        if (
            self.simplified
            and node.name == "Modifiers"
            and not node.children
        ):
            return None

        children = []
        for child in node.children:
            visual_child = self.create_visual_node(child)
            if visual_child is not None:
                children.append(visual_child)

        wrappers = {
            "OrExpr", "AndExpr", "EqualityExpr", "RelationalExpr",
            "AdditiveExpr", "MultiplicativeExpr", "UnaryExpr",
            "PostfixExpr", "Primary"
        }

        # Collapse grammar wrappers in simplified mode only.
        if self.simplified and node.name in wrappers and len(children) == 1:
            return children[0]

        labels = {
            "ClassDecl": "Class Declaration",
            "MemberList": "Members",
            "FieldDecl": "Field Declaration",
            "MethodDecl": "Method Declaration",
            "VarDecl": "Variable Declaration",
            "ParamList": "Parameters",
            "AdditiveExpr": "Addition / Subtraction",
            "MultiplicativeExpr": "Multiplication / Division",
            "RelationalExpr": "Comparison",
            "EqualityExpr": "Equality",
            "OrExpr": "Logical OR",
            "AndExpr": "Logical AND"
        }

        name = node.name

        if self.simplified:
            name = labels.get(node.name, node.name)
            if node.token:
                name = node.token[0]

        # The optional provider is used only for semantic annotations.
        if self.annotation_provider is not None:
            annotation = self.annotation_provider(node)
            if annotation:
                name += "\n" + annotation

        return VisualNode(
            name=name,
            terminal=node.token is not None,
            children=children
        )

    def toggle_mode(self):

        self.simplified = not self.simplified
        self.mode_button.configure(
            text="Full Tree" if self.simplified else "Simplified"
        )
        self.mode_label.configure(
            text="Simplified View" if self.simplified else "Full Parse Tree"
        )

        self.fit_to_window()

    def change_zoom(self, amount):

        factor = 1.25 if amount > 0 else 0.8
        self.zoom = max(0.03, min(3.0, self.zoom * factor))
        self.render()

    def reset_zoom(self):

        self.zoom = 1.0
        self.render()

    def fit_to_window(self):

        if self.tree is None:
            return

        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()

        # A hidden tab may not have a usable size yet.
        if width < 70 or height < 70:
            self.render()
            return

        self.zoom = 1.0

        for _ in range(8):

            self.render()
            bounds = self.canvas.bbox("all")
            if not bounds:
                return

            tree_width = bounds[2] - bounds[0]
            tree_height = bounds[3] - bounds[1]

            scale = min(
                (width - 60) / max(tree_width, 1),
                (height - 60) / max(tree_height, 1),
                1.0
            )

            if scale >= 0.99:
                break

            new_zoom = max(0.03, self.zoom * scale * 0.97)

            if abs(new_zoom - self.zoom) < 0.001:
                break

            self.zoom = new_zoom

        self.render()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def draw(self, tree, annotation_provider=None):

        self.tree = tree
        self.annotation_provider = annotation_provider

        if tree is None:
            self.canvas.delete("all")
            self.canvas.configure(scrollregion=(0, 0, 0, 0))
            return

        self.fit_to_window()

    # Draw both normal and annotated trees using the same canvas.
    def render(self):

        self.canvas.delete("all")
        if self.tree is None:
            return

        tree = self.create_visual_node(self.tree)
        if tree is None:
            return

        self.node_font = font.Font(
            family="Segoe UI",
            size=max(1, int(11 * self.zoom)),
            weight="bold"
        )

        gap = 18 * self.zoom

        # Annotated nodes can contain multiple lines.
        max_lines = max(
            len(node.name.split("\n"))
            for node in tree.walk()
        )
        height = max(
            38 * self.zoom,
            self.node_font.metrics("linespace") * max_lines
            + 16 * self.zoom
        )
        level_gap = height + 40 * self.zoom

        widths = {}
        node_widths = {}
        positions = {}

        def measure(node):

            own_width = max(
                65 * self.zoom,
                max(
                    self.node_font.measure(line)
                    for line in node.name.split("\n")
                ) + 30 * self.zoom
            )

            node_widths[id(node)] = own_width

            child_widths = [
                measure(child)
                for child in node.children
            ]
            total = (
                sum(child_widths)
                + gap * max(0, len(child_widths) - 1)
            )
            widths[id(node)] = max(own_width, total)

            return widths[id(node)]

        def layout(node, left, depth):

            width = widths[id(node)]
            x = left + width / 2
            y = max(20.0, 12 + height / 2) + depth * level_gap
            positions[id(node)] = (x, y)

            children_width = (
                sum(widths[id(child)] for child in node.children)
                + gap * max(0, len(node.children) - 1)
            )

            child_left = left + (width - children_width) / 2

            for child in node.children:
                layout(child, child_left, depth + 1)
                child_left += widths[id(child)] + gap

        total = measure(tree)

        start_x = max(
            30,
            (self.canvas.winfo_width() - total) / 2
        )

        layout(tree, start_x, 0)

        # Draw orthogonal parent-child connections.
        for node in tree.walk():

            if not node.children:
                continue

            x, y = positions[id(node)]
            parent_bottom = y + height / 2
            middle = parent_bottom + (level_gap - height) / 2
            child_positions = [
                positions[id(child)] for child in node.children
            ]

            line_width = max(0.5, 1.5 * self.zoom)
            self.canvas.create_line(
                x, parent_bottom, x, middle,
                fill="#64748b", width=line_width
            )

            xs = [p[0] for p in child_positions]
            self.canvas.create_line(
                min(xs + [x]), middle,
                max(xs + [x]), middle,
                fill="#64748b", width=line_width
            )

            for child_x, child_y in child_positions:
                self.canvas.create_line(
                    child_x, middle,
                    child_x, child_y - height / 2,
                    fill="#64748b", width=line_width
                )

        # Draw the nodes over the connecting lines.
        for node in tree.walk():

            x, y = positions[id(node)]
            width = node_widths[id(node)]

            if node.terminal:
                fill = "#103b3f"
                outline = "#2dd4bf"
                text_color = "#ccfbf1"
            else:
                fill = "#20354c"
                outline = "#57789b"
                text_color = "#e2e8f0"

            self.canvas.create_rectangle(
                x - width / 2,
                y - height / 2,
                x + width / 2,
                y + height / 2,
                fill=fill,
                outline=outline,
                width=max(0.5, 1.5 * self.zoom)
            )
            self.canvas.create_text(
                x, y,
                text=node.name,
                font=self.node_font,
                fill=text_color,
                justify="center"
            )

        bounds = self.canvas.bbox("all")
        if not bounds:
            return

        total_width = max(bounds[2] + 30, self.canvas.winfo_width())
        total_height = max(bounds[3] + 30, self.canvas.winfo_height())

        self.canvas.configure(
            scrollregion=(0, 0, total_width, total_height)
        )

        root_x = positions[id(tree)][0]
        left = max(0, root_x - self.canvas.winfo_width() / 2)
        self.canvas.xview_moveto(left / total_width)
        self.canvas.yview_moveto(0)
