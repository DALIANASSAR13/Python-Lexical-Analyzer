import tkinter as tk
from tkinter import ttk
from GUI.tree_canvas import GraphTree


class SemanticView(ttk.Frame):

    def __init__(self, parent):
        super().__init__(parent)

        self.status = ttk.Label(
            self,
            text="Run the compiler to view semantic results.",
            font=("Arial", 12, "bold")
        )
        self.status.pack(anchor="w", padx=15, pady=15)

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=15, pady=10)

        # Scoped Symbol Table
        symbol_frame = ttk.Frame(notebook)
        notebook.add(symbol_frame, text="Scoped Symbol Table")

        columns = ("kind", "type", "line", "column")
        self.symbols = ttk.Treeview(symbol_frame, columns=columns)

        self.symbols.heading("#0", text="Scope / Symbol")
        self.symbols.heading("kind", text="Kind")
        self.symbols.heading("type", text="Data Type")
        self.symbols.heading("line", text="Line")
        self.symbols.heading("column", text="Column")

        self.symbols.column("#0", width=280)
        self.symbols.column("kind", width=100)
        self.symbols.column("type", width=100)
        self.symbols.column("line", width=55, anchor="center")
        self.symbols.column("column", width=65, anchor="center")

        scrollbar = ttk.Scrollbar(
            symbol_frame, orient="vertical",
            command=self.symbols.yview
        )
        horizontal = ttk.Scrollbar(
            symbol_frame, orient="horizontal",
            command=self.symbols.xview
        )
        self.symbols.configure(
            yscrollcommand=scrollbar.set,
            xscrollcommand=horizontal.set
        )

        symbol_frame.rowconfigure(0, weight=1)
        symbol_frame.columnconfigure(0, weight=1)
        self.symbols.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        # Visual Annotated Parse Tree
        self.visual_tree = GraphTree(notebook)
        notebook.add(self.visual_tree, text="Visual Annotated Tree")

        # Original Annotated Tree Details
        annotated_frame = ttk.Frame(notebook)
        notebook.add(annotated_frame, text="Tree Details")
        self.annotated = self.create_text(annotated_frame, "none")

        # Errors and Warnings
        errors_frame = ttk.Frame(notebook)
        notebook.add(errors_frame, text="Errors & Warnings")
        self.diagnostics = self.create_text(errors_frame, "word")

        self.diagnostics.tag_configure("error", foreground="#fb7185")
        self.diagnostics.tag_configure("warning", foreground="#fbbf24")
        self.diagnostics.tag_configure("success", foreground="#4ade80")

    def create_text(self, parent, wrap):

        text = tk.Text(
            parent,
            font=("Consolas", 11),
            wrap=wrap,
            bg="#0f1724",
            fg="#e2e8f0",
            relief="flat",
            padx=10,
            pady=10,
            state="disabled"
        )

        vertical = ttk.Scrollbar(
            parent, orient="vertical", command=text.yview
        )
        text.configure(yscrollcommand=vertical.set)

        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)
        text.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")

        if wrap == "none":
            horizontal = ttk.Scrollbar(
                parent, orient="horizontal", command=text.xview
            )
            text.configure(xscrollcommand=horizontal.set)
            horizontal.grid(row=1, column=0, sticky="ew")

        return text

    # Read existing semantic metadata without modifying compiler logic.
    @staticmethod
    def get_annotation(node, semantic):

        notes = []
        analyzer = semantic.scope_analyzer
        checker = semantic.type_checker

        symbol = analyzer.symbol_of(node)
        scope = analyzer.scope_of(node)

        inferred_type = (
            checker.type_of(node)
            if checker is not None
            else None
        )

        if inferred_type:
            notes.append(f"Type: {inferred_type}")
        elif symbol is not None:
            notes.append(f"Type: {symbol.data_type}")

        if symbol is not None:
            notes.append(f"{symbol.kind} @ {symbol.scope_name}")

        if scope is not None:
            notes.append(f"Scope: {scope.name}")

        return "\n".join(notes)

    def display(self, result):

        self.symbols.delete(*self.symbols.get_children())

        self.annotated.configure(state="normal")
        self.annotated.delete("1.0", "end")

        self.diagnostics.configure(state="normal")
        self.diagnostics.delete("1.0", "end")

        semantic = result["semantic_result"]

        # Semantic analysis was skipped or not run.
        if semantic is None:

            self.visual_tree.draw(None)

            if result["lexical_errors"] or result["syntax_errors"]:
                message = "Semantic analysis skipped due to previous errors."
            else:
                message = "Run Phase 3 to view semantic results."

            self.status.configure(text=message)
            self.diagnostics.insert("end", message, "warning")

        else:

            self.visual_tree.draw(
                semantic.tree,
                lambda node: self.get_annotation(node, semantic)
            )

            # Display scopes and their symbols.
            scope_items = {}

            for scope in semantic.table.all_scopes():

                parent = scope_items.get(id(scope.parent), "")
                scope_id = self.symbols.insert(
                    parent,
                    "end",
                    text=scope.name,
                    values=(scope.kind, "", "", ""),
                    open=True
                )
                scope_items[id(scope)] = scope_id

                for symbol in scope.all_symbols():

                    name = (
                        symbol.signature()
                        if symbol.is_method
                        else symbol.name
                    )

                    self.symbols.insert(
                        scope_id,
                        "end",
                        text=name,
                        values=(
                            symbol.kind,
                            symbol.data_type,
                            symbol.line if symbol.line is not None else "",
                            symbol.column if symbol.column is not None else ""
                        )
                    )

            # Keep the original detailed annotated tree.
            self.annotated.insert(
                "end", semantic.annotated_tree_text()
            )

            for error in semantic.errors:
                self.diagnostics.insert(
                    "end", str(error) + "\n\n", "error"
                )

            for warning in semantic.warnings:
                self.diagnostics.insert(
                    "end", str(warning) + "\n\n", "warning"
                )

            if semantic.errors:
                self.status.configure(
                    text=f"Semantic errors: {len(semantic.errors)}"
                )
            else:
                self.status.configure(
                    text="Semantic Analysis Successful"
                )
                self.diagnostics.insert(
                    "end", "No semantic errors found.\n", "success"
                )

        self.annotated.configure(state="disabled")
        self.diagnostics.configure(state="disabled")
