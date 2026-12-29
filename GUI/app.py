
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from GUI.compiler_service import run_compiler
from GUI.lexical_view import LexicalView
from GUI.syntax_view import SyntaxView
from GUI.semantic_view import SemanticView


# Theme Colors
BG = "#0d1420"
PANEL = "#172231"
EDITOR = "#0f1724"
BORDER = "#29384b"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
ACCENT = "#22d3ee"
SUCCESS = "#4ade80"
ERROR = "#fb7185"
WARNING = "#fbbf24"


class CompilerApp:

    def __init__(self, root):

        self.root = root
        self.root.title("Mini Java Studio")
        self.root.geometry("1250x720")
        self.root.minsize(1000, 600)
        self.root.configure(bg=BG)

        self.configure_style()
        self.create_header()
        self.create_status_bar()
        self.create_workspace()

        self.apply_dark_theme(self.results_container)

        # Sample source code
        self.editor.insert(
            "1.0",
            "class Student {\n"
            "    int age = 20;\n\n"
            "    public static void main() {\n"
            "    }\n"
            "}"
        )

        self.editor.edit_modified(False)

        self.root.bind(
            "<Control-Return>",
            lambda event: self.compile_source()
        )

    # ==========================================
    # Theme
    # ==========================================

    def configure_style(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure("TFrame", background=PANEL)

        style.configure(
            "TLabel",
            background=PANEL,
            foreground=TEXT,
            font=("Segoe UI", 10)
        )

        style.configure(
            "TNotebook",
            background=PANEL,
            borderwidth=0,
            bordercolor=PANEL
        )

        style.configure(
            "TNotebook.Tab",
            background=PANEL,
            foreground=MUTED,
            padding=(14, 9),
            borderwidth=0,
            font=("Segoe UI", 10)
        )

        style.map(
            "TNotebook.Tab",
            background=[("selected", BORDER)],
            foreground=[("selected", ACCENT)],
            padding=[
                ("selected", (14, 9)),
                ("!selected", (14, 9))
            ]
        )

        style.configure(
            "Treeview",
            background=EDITOR,
            fieldbackground=EDITOR,
            foreground=TEXT,
            borderwidth=0,
            rowheight=32,
            font=("Consolas", 10)
        )

        style.configure(
            "Treeview.Heading",
            background=BORDER,
            foreground=TEXT,
            borderwidth=0,
            font=("Segoe UI", 10, "bold"),
            padding=8
        )

        style.map(
            "Treeview",
            background=[("selected", "#164e63")],
            foreground=[("selected", "#ffffff")]
        )

        style.configure(
            "TEntry",
            fieldbackground=EDITOR,
            foreground=TEXT,
            bordercolor=BORDER,
            padding=7
        )

        style.configure(
            "TButton",
            background=BORDER,
            foreground=TEXT,
            padding=(12, 8),
            borderwidth=0,
            font=("Segoe UI", 10)
        )

        style.map(
            "TButton",
            background=[("active", "#334155")]
        )

        style.configure(
            "Vertical.TScrollbar",
            background=BORDER,
            troughcolor=EDITOR,
            bordercolor=EDITOR
        )

        style.configure(
            "Horizontal.TScrollbar",
            background=BORDER,
            troughcolor=EDITOR,
            bordercolor=EDITOR
        )

    # ==========================================
    # Custom Buttons
    # ==========================================

    def button(self, parent, text, command, primary=False):

        return tk.Button(
            parent,
            text=text,
            command=command,
            bg=ACCENT if primary else BORDER,
            fg=BG if primary else TEXT,
            activebackground="#67e8f9" if primary else "#334155",
            activeforeground=BG if primary else TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            borderwidth=0,
            padx=16,
            pady=9,
            cursor="hand2"
        )

    # ==========================================
    # Top Navigation
    # ==========================================

    def create_header(self):

        header = tk.Frame(self.root, bg=PANEL)
        header.pack(fill="x")

        tk.Label(
            header,
            text="MINI JAVA",
            bg=PANEL,
            fg=ACCENT,
            font=("Segoe UI", 12, "bold")
        ).pack(side="left", padx=(22, 6), pady=18)

        tk.Label(
            header,
            text="Studio",
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI", 12)
        ).pack(side="left")

        self.button(
            header,
            "Run Compiler",
            self.compile_source,
            primary=True
        ).pack(side="right", padx=18, pady=10)

        self.button(
            header,
            "Open File",
            self.open_file
        ).pack(side="right", pady=10)

    # ==========================================
    # Workspace
    # ==========================================

    def create_workspace(self):

        workspace = tk.PanedWindow(
            self.root,
            orient="horizontal",
            bg=BG,
            sashwidth=8,
            relief="flat"
        )

        workspace.pack(
            fill="both", expand=True, padx=12, pady=12
        )

        # Source Code Panel
        editor_panel = tk.Frame(workspace, bg=PANEL)

        workspace.add(
            editor_panel,
            width=400,
            minsize=300
        )

        editor_header = tk.Frame(editor_panel, bg=PANEL)
        editor_header.pack(fill="x", padx=15, pady=12)

        self.filename = tk.Label(
            editor_header,
            text="Untitled.java",
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI", 11, "bold")
        )
        self.filename.pack(side="left")

        self.button(
            editor_header,
            "Clear",
            self.clear_editor
        ).pack(side="right")

        text_frame = tk.Frame(editor_panel, bg=EDITOR)

        text_frame.pack(
            fill="both", expand=True, padx=10, pady=(0, 10)
        )

        self.editor = tk.Text(
            text_frame,
            font=("Consolas", 12),
            bg=EDITOR,
            fg=TEXT,
            insertbackground=ACCENT,
            selectbackground="#164e63",
            padx=15,
            pady=15,
            relief="flat",
            wrap="none",
            undo=True
        )

        vertical = ttk.Scrollbar(
            text_frame, command=self.editor.yview
        )

        horizontal = ttk.Scrollbar(
            text_frame,
            orient="horizontal",
            command=self.editor.xview
        )

        self.editor.configure(
            yscrollcommand=vertical.set,
            xscrollcommand=horizontal.set
        )

        text_frame.rowconfigure(0, weight=1)
        text_frame.columnconfigure(0, weight=1)

        self.editor.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        # Analysis Results Panel
        results_panel = tk.Frame(workspace, bg=PANEL)

        workspace.add(results_panel, minsize=600)

        tk.Label(
            results_panel,
            text="Analysis Results",
            bg=PANEL,
            fg=TEXT,
            font=("Segoe UI", 15, "bold")
        ).pack(anchor="w", padx=18, pady=15)

        navigation = tk.Frame(results_panel, bg=PANEL)
        navigation.pack(fill="x", padx=15)

        self.phase_buttons = {}
        self.views = {}

        self.results_container = ttk.Frame(results_panel)

        self.results_container.pack(
            fill="both", expand=True, pady=10, padx=8
        )

        self.results_container.rowconfigure(0, weight=1)
        self.results_container.columnconfigure(0, weight=1)

        phases = [
            ("Lexical", LexicalView),
            ("Syntax", SyntaxView),
            ("Semantic", SemanticView)
        ]

        for name, view_class in phases:

            button = tk.Button(
                navigation,
                text=name,
                font=("Segoe UI", 11, "bold"),
                relief="flat",
                borderwidth=0,
                padx=20,
                pady=11,
                cursor="hand2",
                command=lambda phase=name: self.select_phase(phase)
            )

            button.pack(
                side="left",
                fill="x",
                expand=True,
                padx=3
            )

            self.phase_buttons[name] = button

            view = view_class(self.results_container)

            view.grid(row=0, column=0, sticky="nsew")

            self.views[name] = view

        self.select_phase("Lexical")

        self.editor.bind(
            "<<Modified>>", self.source_changed
        )

    # ==========================================
    # Dark Theme for Existing Views
    # ==========================================

    def apply_dark_theme(self, widget):

        for child in widget.winfo_children():

            if isinstance(child, tk.Text):

                child.configure(
                    bg=EDITOR,
                    fg=TEXT,
                    insertbackground=ACCENT,
                    selectbackground="#164e63",
                    relief="flat"
                )

                child.tag_configure(
                    "error", foreground=ERROR
                )

                child.tag_configure(
                    "success", foreground=SUCCESS
                )

                child.tag_configure(
                    "warning", foreground=WARNING
                )

            elif isinstance(child, tk.Canvas):

                child.configure(bg=EDITOR)

            self.apply_dark_theme(child)

        self.views["Lexical"].errors.configure(fg=ERROR)

    # ==========================================
    # Phase Navigation
    # ==========================================

    def select_phase(self, name):

        for phase, button in self.phase_buttons.items():

            selected = phase == name

            button.configure(
                bg=ACCENT if selected else BORDER,
                fg=BG if selected else MUTED,
                activebackground=ACCENT,
                activeforeground=BG
            )

        self.views[name].tkraise()

    # ==========================================
    # Status Bar
    # ==========================================

    def create_status_bar(self):

        self.status = tk.Label(
            self.root,
            text="Ready - Ctrl + Enter to run compiler",
            bg=PANEL,
            fg=MUTED,
            anchor="w",
            font=("Segoe UI", 10),
            padx=20,
            pady=10
        )

        self.status.pack(fill="x", side="bottom")

    def source_changed(self, event=None):

        if self.editor.edit_modified():

            self.editor.edit_modified(False)

            self.status.configure(
                text="Source changed - Run to update results.",
                fg=MUTED
            )

    # ==========================================
    # File Handling
    # ==========================================

    def open_file(self):

        path = filedialog.askopenfilename(
            filetypes=[
                ("Java Files", "*.java"),
                ("Text Files", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if not path:
            return

        try:

            source = Path(path).read_text(
                encoding="utf-8-sig"
            )

            self.editor.delete("1.0", "end")
            self.editor.insert("1.0", source)

            self.filename.configure(text=Path(path).name)

        except (OSError, UnicodeError) as error:

            messagebox.showerror("File Error", str(error))

    def clear_editor(self):

        self.editor.delete("1.0", "end")
        self.filename.configure(text="Untitled.java")

    # ==========================================
    # Source Code Highlighting
    # ==========================================

    def highlight_tokens(self, tokens):

        colors = {
            "keyword": "#c084fc",
            "literal": "#86efac",
            "operator": "#67e8f9"
        }

        for tag, color in colors.items():

            self.editor.tag_configure(
                tag, foreground=color
            )

            self.editor.tag_remove(tag, "1.0", "end")

        keyword_types = {
            "CLASS", "PUBLIC", "STATIC", "VOID",
            "INT", "FLOAT", "BOOLEAN_TYPE", "CHAR",
            "STRING_TYPE", "IF", "ELSE", "WHILE",
            "FOR", "RETURN", "MAIN"
        }

        for lexeme, token_type, line, column in tokens:

            if token_type in keyword_types:
                tag = "keyword"

            elif token_type in {"NUMBER", "STRING", "BOOLEAN"}:
                tag = "literal"

            elif token_type in {"ASSIGN", "MATHOP", "LOGOP"}:
                tag = "operator"

            else:
                continue

            start = f"{line}.{column - 1}"
            end = f"{start}+{len(lexeme)}c"

            self.editor.tag_add(tag, start, end)

    # ==========================================
    # Compiler Integration
    # ==========================================

    def compile_source(self):

        source = self.editor.get("1.0", "end-1c")

        if not source.strip():

            messagebox.showwarning(
                "Empty Source", "Enter Mini Java source code."
            )

            return

        try:

            result = run_compiler(source)

            self.highlight_tokens(result["tokens"])

            self.views["Lexical"].display(result)
            self.views["Syntax"].display(result)
            self.views["Semantic"].display(result)

            if result["lexical_errors"]:

                self.select_phase("Lexical")

                message = (
                    f"Lexical errors: "
                    f"{len(result['lexical_errors'])}"
                )

                color = ERROR

            elif result["syntax_errors"]:

                self.select_phase("Syntax")

                message = (
                    f"Syntax errors: "
                    f"{len(result['syntax_errors'])}"
                )

                color = ERROR

            else:

                semantic = result["semantic_result"]

                if semantic is None:

                    message = "Semantic analysis not completed."
                    color = WARNING

                elif semantic.errors:

                    self.select_phase("Semantic")

                    message = (
                        f"Semantic errors: {len(semantic.errors)}"
                    )

                    color = ERROR

                else:

                    message = (
                        "Compilation successful | "
                        f"Warnings: {len(semantic.warnings)}"
                    )

                    color = SUCCESS

            self.status.configure(text=message, fg=color)

        except Exception as error:

            self.status.configure(
                text="Compilation failed.",
                fg=ERROR
            )

            messagebox.showerror(
                "Compiler Error", str(error)
            )


if __name__ == "__main__":

    root = tk.Tk()
    app = CompilerApp(root)
    root.mainloop()
