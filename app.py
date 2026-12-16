import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from documents import duplicates, propose_groups, export_document
from core import scan, database, cached_analysis, export_copy, validate_roots, MODEL

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student Archive Sorter")
        self.geometry("1000x650")
        self.source = tk.StringVar()
        self.output = tk.StringVar()
        self.model = tk.StringVar(value=MODEL)
        self.status = tk.StringVar(value="Choose source and output folders.")
        self.events = queue.Queue()
        self.stop = threading.Event()
        self.rows = {}
        self.duplicate_paths = {}
        self.languages = tk.StringVar(value="deu+eng+fra")
        self.roots = None
        self.busy = False
        for label, var in [("Source", self.source), ("Output", self.output)]:
            row = ttk.Frame(self, padding=5)
            row.pack(fill="x")
            ttk.Label(row, text=label, width=10).pack(side="left")
            ttk.Entry(row, textvariable=var).pack(side="left", fill="x", expand=True)
            ttk.Button(row, text="Browse", command=lambda v=var: self.browse(v)).pack(side="left")
        row = ttk.Frame(self, padding=5)
        row.pack(fill="x")
        ttk.Label(row, text="Model").pack(side="left")
        ttk.Entry(row, textvariable=self.model, width=25).pack(side="left")
        self.start_button = ttk.Button(row, text="Analyze / Resume", command=self.start)
        self.start_button.pack(side="left")
        ttk.Button(row, text="Pause", command=self.stop.set).pack(side="left")
        self.export_button = ttk.Button(row, text="Export copies", command=self.export, state="disabled")
        self.export_button.pack(side="left")
        self.pdf_button = ttk.Button(row, text="Review / export PDFs", command=self.pdf_review)
        self.pdf_button.pack(side="left")
        ttk.Entry(row, textvariable=self.languages, width=15).pack(side="left")
        ttk.Label(row, text="OCR languages").pack(side="left")
        self.tree = ttk.Treeview(self, columns=("file","title","date","kind","review"), show="headings")
        for col, width in zip(self.tree["columns"], [260,300,100,100,200]):
            self.tree.heading(col, text=col.title())
            self.tree.column(col, width=width)
        self.tree.pack(fill="both", expand=True, padx=5)
        self.tree.bind("<Double-1>", self.edit)
        self.progress = ttk.Progressbar(self)
        self.progress.pack(fill="x", padx=5)
        ttk.Label(self, textvariable=self.status, wraplength=950).pack(pady=5)
        self.after(100, self.poll)

    def browse(self, var):
        path = filedialog.askdirectory()
        if path:
            var.set(path)

    def start(self):
        if self.busy:
            return
        try:
            if not self.source.get() or not self.output.get():
                raise ValueError("Choose both folders first")
            self.roots = validate_roots(Path(self.source.get()), Path(self.output.get()))
        except Exception as exc:
            messagebox.showerror("Folders", str(exc))
            return
        self.rows.clear()
        self.duplicate_paths = {}
        self.tree.delete(*self.tree.get_children())
        self.stop.clear()
        self.busy = True
        self.start_button.config(state="disabled")
        self.export_button.config(state="disabled")
        threading.Thread(target=self.worker, args=(*self.roots, self.model.get()), daemon=True).start()

    def worker(self, source, output, model):
        try:
            output.mkdir(parents=True, exist_ok=True)
            paths = scan(source)
            repeated = duplicates(paths)
            self.events.put(("duplicates", repeated))
            conn = database(output / ".archive-analysis.sqlite")
            try:
                for i, path in enumerate(paths, 1):
                    if self.stop.is_set():
                        break
                    try:
                        data = cached_analysis(conn, path, str(path.relative_to(source).parent), model)
                        if path in repeated:
                            data = dict(data, review=True, reason="Exact duplicate of " + str(repeated[path].relative_to(source)))
                    except Exception as exc:
                        data = {"title":path.stem,"date":"","kind":"other","review":True,"reason":str(exc)}
                    self.events.put(("page", path, data, i, len(paths)))
            finally:
                conn.close()
            self.events.put(("done", "Paused" if self.stop.is_set() else "Analysis complete. Review rows before export."))
        except Exception as exc:
            self.events.put(("done", str(exc)))

    def poll(self):
        try:
            while True:
                event = self.events.get_nowait()
                if event[0] == "duplicates":
                    self.duplicate_paths = event[1]
                elif event[0] == "page":
                    _, path, data, i, total = event
                    item = self.tree.insert("", "end", values=self.values(path, data))
                    self.rows[item] = (path, data)
                    self.progress.configure(maximum=max(total,1), value=i)
                    self.status.set(f"Analyzed {i}/{total}: {path.name}")
                elif event[0] == "done":
                    self.busy = False
                    self.start_button.config(state="normal")
                    self.export_button.config(state="normal" if self.rows else "disabled")
                    self.status.set(event[1])
        except queue.Empty:
            pass
        self.after(100, self.poll)

    def values(self, path, data):
        return (str(path.relative_to(self.roots[0])), data.get("title",""), data.get("date",""),
                data.get("kind",""), data.get("reason","") if data.get("review") else "")

    def edit(self, event):
        if self.busy:
            return
        item = self.tree.identify_row(event.y)
        if item not in self.rows:
            return
        path, data = self.rows[item]
        dialog = tk.Toplevel(self)
        dialog.title("Review metadata")
        dialog.grab_set()
        vars = {}
        for key in ("title","date","kind","page_number"):
            ttk.Label(dialog,text=key.title()).pack()
            vars[key] = tk.StringVar(value=data.get(key) if data.get(key) is not None else "")
            ttk.Entry(dialog,textvariable=vars[key],width=65).pack()
        ttk.Label(dialog,text=data.get("reason",""),wraplength=500).pack()
        review = tk.BooleanVar(value=data.get("review",True))
        ttk.Checkbutton(dialog,text="Needs review",variable=review).pack()
        def save():
            data.update({k:v.get() for k,v in vars.items()})
            try:
                data["page_number"] = int(data["page_number"]) if data["page_number"] else None
            except ValueError:
                messagebox.showerror("Page number", "Enter an integer or leave blank", parent=dialog)
                return
            data["review"] = review.get()
            self.tree.item(item,values=self.values(path,data))
            dialog.destroy()
        ttk.Button(dialog,text="Save",command=save).pack(pady=8)

    def pdf_review(self):
        if self.busy or not self.rows:
            return
        dialog = tk.Toplevel(self)
        dialog.title("Review suggested PDF groups")
        dialog.geometry("950x550")
        dialog.grab_set()
        groups = propose_groups([(p,d) for p,d in self.rows.values() if p not in self.duplicate_paths])
        ttk.Label(dialog,text="Select groups to export. Double-click a group to split it into individual pages.").pack()
        listing = tk.Listbox(dialog,selectmode="extended",exportselection=False)
        listing.pack(fill="both",expand=True)
        def refresh():
            listing.delete(0,"end")
            for group in groups:
                listing.insert("end",f"{len(group)} page(s) | " + " | ".join(str(p.relative_to(self.roots[0])) for p,d in group))
        def split(event):
            selection = listing.curselection()
            if len(selection) == 1:
                i = selection[0]
                groups[i:i+1] = [[row] for row in groups[i]]
                refresh()
        def merge():
            indexes = list(listing.curselection())
            if len(indexes) < 2 or indexes != list(range(indexes[0],indexes[-1]+1)):
                messagebox.showerror("Merge","Select adjacent groups.",parent=dialog)
                return
            combined = [row for i in indexes for row in groups[i]]
            if len({p.parent for p,d in combined}) != 1:
                messagebox.showerror("Merge","Groups must be in the same folder.",parent=dialog)
                return
            groups[indexes[0]:indexes[-1]+1] = [combined]
            refresh()
        def run():
            selected = [groups[i] for i in listing.curselection()]
            if not selected:
                return
            languages = self.languages.get().strip()
            if not messagebox.askyesno("Export", "Create searchable PDFs for selected groups? OCR may contain errors.",parent=dialog):
                return
            dialog.destroy()
            self.busy = True
            self.stop.clear()
            self.start_button.config(state="disabled")
            self.export_button.config(state="disabled")
            threading.Thread(target=self.pdf_worker,args=(selected,self.roots,languages),daemon=True).start()
        listing.bind("<Double-1>",split)
        ttk.Button(dialog,text="Merge selected adjacent groups",command=merge).pack()
        ttk.Button(dialog,text="Export selected PDFs",command=run).pack()
        refresh()

    def pdf_worker(self, groups, roots, languages):
        count = 0
        errors = []
        for group in groups:
            if self.stop.is_set():
                break
            try:
                export_document(group,*roots,languages)
                count += 1
            except Exception as exc:
                errors.append(str(exc))
        self.events.put(("done",f"Created {count} PDFs; {len(errors)} failed or already existed. " + (errors[0] if errors else "")))

    def export(self):
        if self.busy or not self.rows:
            return
        if not messagebox.askyesno("Export", "Copy analyzed pages to output, excluding exact duplicates? Originals will not be changed."):
            return
        self.busy = True
        self.start_button.config(state="disabled")
        self.export_button.config(state="disabled")
        threading.Thread(target=self.export_worker,args=([(p,d) for p,d in self.rows.values() if p not in self.duplicate_paths],self.roots),daemon=True).start()

    def export_worker(self, rows, roots):
        count = 0
        try:
            for path, data in rows:
                export_copy(path,*roots,data)
                count += 1
            self.events.put(("done",f"Exported {count} pages. Originals unchanged."))
        except Exception as exc:
            self.events.put(("done",f"Export stopped after {count} pages: {exc}"))

if __name__ == "__main__":
    App().mainloop()
