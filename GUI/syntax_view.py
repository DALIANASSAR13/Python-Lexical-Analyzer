
import tkinter as tk
from tkinter import ttk
from GUI.tree_canvas import GraphTree


class SyntaxView(ttk.Frame):

    def __init__(self, parent):
        super().__init__(parent)

        self.status = ttk.Label(
            self,
            text="Run the compiler to view syntax results.",
            font=("Arial", 12, "bold")
        )
        self.status.pack(anchor="w", padx=15, pady=15)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=15, pady=10)

        # Visual Parse Tree
        self.graph_tree = GraphTree(notebook)
        notebook.add(self.graph_tree, text="Visual Parse Tree")

        # Tree Details
        tree_frame = ttk.Frame(notebook)
        notebook.add(tree_frame, text="Tree Details")

        self.tree = ttk.Treeview(
            tree_frame,
            columns=("line", "column")
        )

        self.tree.heading("#0", text="Parse Tree")
        self.tree.heading("line", text="Line")
        self.tree.heading("column", text="Column")

        self.tree.column("#0", width=350)
        self.tree.column("line", width=70, anchor="center")
        self.tree.column("column", width=70, anchor="center")

        scrollbar = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Syntax Errors
        errors_frame = ttk.Frame(notebook)
        notebook.add(errors_frame, text="Syntax Errors")

        self.errors = tk.Text(
            errors_frame,
            font=("Consolas", 11),
            wrap="word",
            bg="#ffffff",
            fg="#dc2626",
            relief="flat",
            state="disabled"
        )

        self.errors.pack(
            fill="both", expand=True, padx=10, pady=10
        )

        self.errors.tag_configure(
            "error", foreground="#dc2626"
        )

        self.errors.tag_configure(
            "success", foreground="#15803d"
        )

        self.errors.tag_configure(
            "warning", foreground="#b45309"
        )

    def insert_node(self, node, parent="", depth=0):

        line, column = "", ""

        if node.token:
            line = node.token[2]
            column = node.token[3]

        item = self.tree.insert(
            parent,
            "end",
            text=node.name,
            values=(line, column),
            open=depth < 3
        )

        for child in node.children:
            self.insert_node(child, item, depth + 1)

    def display(self, result):

        self.tree.delete(*self.tree.get_children())

        tree = result["parse_tree"]
        errors = result["syntax_errors"]
        lex_errors = result["lexical_errors"]

        # Draw the graphical tree
        self.graph_tree.draw(tree)

        # Display tree details
        if tree is not None:
            self.insert_node(tree)

        # Clear previous errors
        self.errors.configure(state="normal")
        self.errors.delete("1.0", "end")

        if errors:

            self.status.configure(
                text=f"Syntax errors: {len(errors)}"
            )

            for error in errors:
                self.errors.insert(
                    "end", str(error) + "\n\n", "error"
                )

        elif lex_errors:

            self.status.configure(
                text="Lexical errors found - parse tree may be incomplete."
            )

            self.errors.insert(
                "end",
                "Lexical errors must be resolved first.",
                "warning"
            )

        else:

            self.status.configure(
                text="Syntax Analysis Successful"
            )

            self.errors.insert(
                "end",
                "No syntax errors found.",
                "success"
            )

        self.errors.configure(state="disabled")
