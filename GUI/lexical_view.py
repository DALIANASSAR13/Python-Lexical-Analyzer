
import tkinter as tk
from tkinter import ttk


class LexicalView(ttk.Frame):

    def __init__(self, parent):
        super().__init__(parent)

        self.tokens = []

        # Analysis status
        self.status = ttk.Label(
            self,
            text="Run the compiler to view lexical results.",
            font=("Arial", 12, "bold")
        )
        self.status.pack(anchor="w", padx=15, pady=15)

        # Search bar
        search_frame = ttk.Frame(self)
        search_frame.pack(fill="x", padx=15, pady=5)

        ttk.Label(search_frame, text="Search tokens:").pack(
            side="left", padx=(0, 10)
        )

        self.search_var = tk.StringVar()

        search_entry = ttk.Entry(
            search_frame,
            textvariable=self.search_var
        )

        search_entry.pack(side="left", fill="x", expand=True)

        self.search_var.trace_add("write", self.filter_tokens)

        # Results tabs
        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=15, pady=10)

        # Tokens Tab
        token_frame = ttk.Frame(notebook)
        notebook.add(token_frame, text="Tokens")

        self.token_table = self.create_table(
            token_frame,
            ("No.", "Lexeme", "Token Type", "Line", "Column"),
            (45, 180, 130, 55, 65)
        )

        # Identifier Table Tab
        identifier_frame = ttk.Frame(notebook)
        notebook.add(identifier_frame, text="Identifier Table")

        self.identifier_table = self.create_table(
            identifier_frame,
            ("Identifier", "First Line", "Column", "Occurrences"),
            (200, 90, 80, 100)
        )

        # Lexical Errors Tab
        errors_frame = ttk.Frame(notebook)
        notebook.add(errors_frame, text="Lexical Errors")

        self.errors = tk.Text(
            errors_frame,
            font=("Consolas", 11),
            bg="#ffffff",
            fg="#dc2626",
            wrap="word",
            relief="flat",
            state="disabled"
        )

        self.errors.pack(fill="both", expand=True, padx=10, pady=10)

        self.errors.tag_configure("success", foreground="#15803d")

    def create_table(self, parent, columns, widths):

        table = ttk.Treeview(
            parent,
            columns=columns,
            show="headings"
        )

        for column, width in zip(columns, widths):
            table.heading(column, text=column)
            table.column(column, width=width, anchor="center")

        vertical = ttk.Scrollbar(
            parent, orient="vertical", command=table.yview
        )

        horizontal = ttk.Scrollbar(
            parent, orient="horizontal", command=table.xview
        )

        table.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

        table.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        return table

    def filter_tokens(self, *args):

        self.token_table.delete(*self.token_table.get_children())

        query = self.search_var.get().lower().strip()

        for number, token in enumerate(self.tokens, start=1):

            lexeme, token_type, line, column = token

            if query in f"{lexeme} {token_type}".lower():

                self.token_table.insert(
                    "",
                    "end",
                    values=(number, lexeme, token_type, line, column)
                )

    def display(self, result):

        self.tokens = result["tokens"]
        identifiers = result["identifiers"]
        errors = result["lexical_errors"]

        # Display tokens
        self.filter_tokens()

        # Display identifier table
        self.identifier_table.delete(
            *self.identifier_table.get_children()
        )

        for name, info in identifiers.items():

            self.identifier_table.insert(
                "",
                "end",
                values=(
                    name,
                    info["line"],
                    info["column"],
                    info["count"]
                )
            )

        # Display analysis summary
        self.status.configure(
            text=(
                f"Tokens: {len(self.tokens)}  |  "
                f"Identifiers: {len(identifiers)}  |  "
                f"Errors: {len(errors)}"
            )
        )

        # Display errors
        self.errors.configure(state="normal")
        self.errors.delete("1.0", "end")

        if errors:
            for error in errors:
                self.errors.insert("end", str(error) + "\n\n")
        else:
            self.errors.insert(
                "end",
                "Lexical Analysis Successful. No errors found.",
                "success"
            )

        self.errors.configure(state="disabled")
