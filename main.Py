import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import subprocess
import sys
import threading
import queue

from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Token


class SimpleIDE:

    def __init__(self, root):

        self.root = root
        self.root.title("PyStudio 3.0 - Untitled")
        self.root.geometry("1100x750")

        self.file_path = None
        self.process = None

        self.output_queue = queue.Queue()

        self.create_menu()
        self.create_widgets()
        self.setup_syntax_highlighting()
        self.bind_shortcuts()

        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

        self.poll_output()

    # ---------------- MENU BAR ----------------

    def create_menu(self):

        menu_bar = tk.Menu(self.root)
        self.root.config(menu=menu_bar)

        file_menu = tk.Menu(menu_bar, tearoff=0)

        file_menu.add_command(
            label="New",
            accelerator="Ctrl+N",
            command=self.new_file
        )

        file_menu.add_command(
            label="Open",
            accelerator="Ctrl+O",
            command=self.open_file
        )

        file_menu.add_command(
            label="Save",
            accelerator="Ctrl+S",
            command=self.save_file
        )

        file_menu.add_command(
            label="Save As",
            command=self.save_as_file
        )

        file_menu.add_separator()

        file_menu.add_command(
            label="Exit",
            command=self.close_app
        )

        menu_bar.add_cascade(label="File", menu=file_menu)

        run_menu = tk.Menu(menu_bar, tearoff=0)

        run_menu.add_command(
            label="Run Code",
            accelerator="F5",
            command=self.run_code
        )

        run_menu.add_command(
            label="Stop Execution",
            accelerator="Shift+F5",
            command=self.stop_code
        )

        menu_bar.add_cascade(label="Run", menu=run_menu)

    # ---------------- GUI ----------------

    def create_widgets(self):

        toolbar = tk.Frame(
            self.root,
            bg="#2d2d2d",
            height=40
        )

        toolbar.pack(side=tk.TOP, fill=tk.X)

        self.run_btn = tk.Button(
            toolbar,
            text="▶ Run (F5)",
            bg="#28a745",
            fg="white",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=15,
            command=self.run_code
        )

        self.run_btn.pack(side=tk.LEFT, padx=10, pady=5)

        self.stop_btn = tk.Button(
            toolbar,
            text="■ Stop",
            bg="#dc3545",
            fg="white",
            relief=tk.FLAT,
            padx=15,
            command=self.stop_code,
            state=tk.DISABLED
        )

        self.stop_btn.pack(side=tk.LEFT, padx=5)

        clear_btn = tk.Button(
            toolbar,
            text="Clear Output",
            bg="#444444",
            fg="white",
            relief=tk.FLAT,
            command=self.clear_console
        )

        clear_btn.pack(side=tk.LEFT, padx=5)

        paned = tk.PanedWindow(
            self.root,
            orient=tk.VERTICAL,
            sashwidth=5,
            bg="#3c3c3c"
        )

        paned.pack(fill=tk.BOTH, expand=True)

        # Editor container

        editor_frame = tk.Frame(
            paned,
            bg="#1e1e1e"
        )

        self.line_numbers = tk.Text(
            editor_frame,
            width=4,
            padx=5,
            pady=10,
            bg="#252526",
            fg="#858585",
            font=("Consolas", 13),
            state=tk.DISABLED,
            wrap=tk.NONE,
            relief=tk.FLAT,
            takefocus=0
        )

        self.line_numbers.pack(
            side=tk.LEFT,
            fill=tk.Y
        )

        self.editor = scrolledtext.ScrolledText(
            editor_frame,
            font=("Consolas", 13),
            bg="#1e1e1e",
            fg="#d4d4d4",
            insertbackground="white",
            undo=True,
            wrap=tk.NONE,
            padx=10,
            pady=10
        )

        self.editor.pack(
            side=tk.LEFT,
            fill=tk.BOTH,
            expand=True
        )

        paned.add(editor_frame, height=500)

        # Console container

        console_frame = tk.Frame(
            paned,
            bg="#121212"
        )

        self.console = scrolledtext.ScrolledText(
            console_frame,
            font=("Consolas", 11),
            bg="#121212",
            fg="#00ff66",
            state=tk.DISABLED,
            padx=10,
            pady=10
        )

        self.console.pack(
            fill=tk.BOTH,
            expand=True
        )

        self.console.tag_configure(
            "error",
            foreground="#ff5555"
        )

        self.console.tag_configure(
            "system",
            foreground="#aaaaaa"
        )

        # Interactive input area

        input_frame = tk.Frame(
            console_frame,
            bg="#252526"
        )

        input_frame.pack(
            fill=tk.X,
            side=tk.BOTTOM
        )

        tk.Label(
            input_frame,
            text="Input:",
            bg="#252526",
            fg="white",
            font=("Consolas", 10)
        ).pack(side=tk.LEFT, padx=5)

        self.input_entry = tk.Entry(
            input_frame,
            bg="#1e1e1e",
            fg="white",
            insertbackground="white",
            font=("Consolas", 11),
            state=tk.DISABLED
        )

        self.input_entry.pack(
            side=tk.LEFT,
            fill=tk.X,
            expand=True,
            padx=5,
            pady=5
        )

        self.input_entry.bind(
            "<Return>",
            self.send_input
        )

        self.send_btn = tk.Button(
            input_frame,
            text="Send",
            command=self.send_input,
            state=tk.DISABLED
        )

        self.send_btn.pack(
            side=tk.RIGHT,
            padx=5
        )

        paned.add(console_frame, height=230)

        self.editor.bind(
            "<KeyRelease>",
            self.on_editor_change
        )

        self.editor.bind(
            "<MouseWheel>",
            self.update_line_numbers
        )

        self.update_line_numbers()

    # ---------------- SYNTAX HIGHLIGHTING ----------------

    def setup_syntax_highlighting(self):

        self.editor.tag_configure(
            "keyword",
            foreground="#569CD6"
        )

        self.editor.tag_configure(
            "string",
            foreground="#CE9178"
        )

        self.editor.tag_configure(
            "comment",
            foreground="#6A9955"
        )

        self.editor.tag_configure(
            "number",
            foreground="#B5CEA8"
        )

        self.editor.tag_configure(
            "function",
            foreground="#DCDCAA"
        )

    def highlight_syntax(self, event=None):

        code = self.editor.get("1.0", "end-1c")

        tags = [
            "keyword",
            "string",
            "comment",
            "number",
            "function"
        ]

        for tag in tags:
            self.editor.tag_remove(tag, "1.0", tk.END)

        position = 0

        for token_type, value in lex(code, PythonLexer()):

            start = f"1.0+{position}c"
            end = f"1.0+{position + len(value)}c"

            if token_type in Token.Keyword:
                self.editor.tag_add("keyword", start, end)

            elif token_type in Token.Literal.String:
                self.editor.tag_add("string", start, end)

            elif token_type in Token.Comment:
                self.editor.tag_add("comment", start, end)

            elif token_type in Token.Literal.Number:
                self.editor.tag_add("number", start, end)

            elif token_type in Token.Name.Function:
                self.editor.tag_add("function", start, end)

            position += len(value)

    # ---------------- LINE NUMBERS ----------------

    def update_line_numbers(self, event=None):

        self.line_numbers.config(state=tk.NORMAL)

        self.line_numbers.delete("1.0", tk.END)

        count = int(
            self.editor.index("end-1c").split(".")[0]
        )

        lines = "\n".join(
            str(i) for i in range(1, count + 1)
        )

        self.line_numbers.insert("1.0", lines)

        self.line_numbers.config(state=tk.DISABLED)

    def on_editor_change(self, event=None):

        self.highlight_syntax()
        self.update_line_numbers()

    # ---------------- SHORTCUTS ----------------

    def bind_shortcuts(self):

        self.root.bind(
            "<Control-n>",
            lambda e: self.new_file()
        )

        self.root.bind(
            "<Control-o>",
            lambda e: self.open_file()
        )

        self.root.bind(
            "<Control-s>",
            lambda e: self.save_file()
        )

        self.root.bind(
            "<F5>",
            lambda e: self.run_code()
        )

        self.root.bind(
            "<Shift-F5>",
            lambda e: self.stop_code()
        )

    # ---------------- FILE OPERATIONS ----------------

    def new_file(self):

        self.editor.delete("1.0", tk.END)

        self.file_path = None

        self.root.title("PyStudio 3.0 - Untitled")

        self.update_line_numbers()
        self.highlight_syntax()

    def open_file(self):

        path = filedialog.askopenfilename(
            filetypes=[
                ("Python Files", "*.py"),
                ("All Files", "*.*")
            ]
        )

        if path:

            try:

                with open(
                    path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    content = file.read()

                self.editor.delete("1.0", tk.END)
                self.editor.insert("1.0", content)

                self.file_path = path

                self.root.title(
                    f"PyStudio 3.0 - {path}"
                )

                self.update_line_numbers()
                self.highlight_syntax()

            except Exception as e:

                messagebox.showerror(
                    "Open Error",
                    str(e)
                )

    def save_file(self):

        if self.file_path:

            try:

                with open(
                    self.file_path,
                    "w",
                    encoding="utf-8"
                ) as file:

                    file.write(
                        self.editor.get("1.0", "end-1c")
                    )

                return True

            except Exception as e:

                messagebox.showerror(
                    "Save Error",
                    str(e)
                )

                return False

        return self.save_as_file()

    def save_as_file(self):

        path = filedialog.asksaveasfilename(
            defaultextension=".py",
            filetypes=[
                ("Python Files", "*.py")
            ]
        )

        if path:

            self.file_path = path

            if self.save_file():

                self.root.title(
                    f"PyStudio 3.0 - {path}"
                )

                return True

        return False

    # ---------------- CONSOLE FUNCTIONS ----------------

    def write_console(self, text, tag=None):

        self.console.config(state=tk.NORMAL)

        self.console.insert(
            tk.END,
            text,
            tag if tag else ()
        )

        self.console.see(tk.END)

        self.console.config(state=tk.DISABLED)

    def clear_console(self):

        self.console.config(state=tk.NORMAL)

        self.console.delete("1.0", tk.END)

        self.console.config(state=tk.DISABLED)

    # ---------------- RUN PYTHON CODE ----------------

    def run_code(self):

        if self.process is not None:
            return

        if not self.save_file():
            return

        self.clear_console()

        self.write_console(
            f"> Running {self.file_path}...\n\n",
            "system"
        )

        try:

            self.process = subprocess.Popen(
                [
                    sys.executable,
                    "-u",
                    self.file_path
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1
            )

            process = self.process

            self.run_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)

            self.input_entry.config(state=tk.NORMAL)
            self.send_btn.config(state=tk.NORMAL)

            self.input_entry.focus_set()

            # Start output reader threads

            threading.Thread(
                target=self.read_stream,
                args=(process, process.stdout, "output"),
                daemon=True
            ).start()

            threading.Thread(
                target=self.read_stream,
                args=(process, process.stderr, "error"),
                daemon=True
            ).start()

            # Start process monitoring thread

            threading.Thread(
                target=self.wait_for_process,
                args=(process,),
                daemon=True
            ).start()

        except Exception as e:

            self.write_console(
                f"Execution failed: {e}\n",
                "error"
            )

            self.finish_execution()

    # ---------------- READ OUTPUT ----------------


    def read_stream(self, process, stream, channel):

        try:
            while True:

                line = stream.readline()

                if not line:
                    break

                self.output_queue.put(
                    ("output", process, line, channel)
            )

        except Exception as e:

            self.output_queue.put(
                ("output", process, f"\nReader error: {e}\n", "error")
        )

        finally:
            stream.close()

    # ---------------- MONITOR PROCESS ----------------

    def wait_for_process(self, process):

        return_code = process.wait()

        self.output_queue.put(
            ("finished", process, return_code, None)
        )

    # ---------------- UPDATE GUI OUTPUT ----------------

    def poll_output(self):

        try:

            while True:

                event = self.output_queue.get_nowait()

                event_type = event[0]
                process = event[1]

                if event_type == "output":

                    content = event[2]
                    channel = event[3]

                    if process is self.process:

                        tag = "error" if channel == "error" else None

                        self.write_console(content, tag)

                elif event_type == "finished":

                    return_code = event[2]

                    if process is self.process:

                        if return_code == 0:

                            self.write_console(
                                "\n\n[Process finished successfully]",
                                "system"
                            )

                        else:

                            self.write_console(
                                f"\n\n[Process exited with code {return_code}]",
                                "error"
                            )

                        self.finish_execution()

        except queue.Empty:
            pass

        if self.root.winfo_exists():

            self.root.after(50, self.poll_output)

    # ---------------- SEND USER INPUT ----------------

    def send_input(self, event=None):

        if self.process is None:
            return

        user_input = self.input_entry.get()

        try:

            self.process.stdin.write(user_input + "\n")
            self.process.stdin.flush()

            self.input_entry.delete(0, tk.END)

        except (BrokenPipeError, OSError, ValueError):

            self.write_console(
                "\nCannot send input: process has ended.\n",
                "error"
            )

    # ---------------- STOP EXECUTION ----------------

    def stop_code(self):

        if self.process is not None:

            try:

                self.process.terminate()

                self.write_console(
                    "\n[Stopping program...]\n",
                    "system"
                )

                process = self.process

                # Force termination if graceful termination
                # does not complete within 1.5 seconds.

                def force_stop():

                    try:

                        if process.poll() is None:
                            process.kill()

                    except OSError:
                        pass

                self.root.after(1500, force_stop)

            except OSError as e:

                self.write_console(
                    f"\nStop failed: {e}\n",
                    "error"
                )

    # ---------------- RESET EXECUTION STATE ----------------

    def finish_execution(self):

        self.process = None

        self.run_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

        self.input_entry.config(state=tk.DISABLED)
        self.send_btn.config(state=tk.DISABLED)

    # ---------------- CLOSE APPLICATION ----------------

    def close_app(self):

        if self.process is not None:

            try:
                self.process.kill()
            except OSError:
                pass

        self.root.destroy()


# ---------------- MAIN PROGRAM ----------------

if __name__ == "__main__":

    root = tk.Tk()

    app = SimpleIDE(root)

    root.mainloop()
