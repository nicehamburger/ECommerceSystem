# Tkinter helper widgets components used by views

import tkinter as tk
from tkinter import ttk

class LabeledEntry:
    """
    A tiny helper combining a Label + Entry placed on a grid row.
    Usage: LabeledEntry(parent, "Label:", row) creates a label in
    column 0 and an entry in column 1. Use .get() and .set(v).
    """
    def __init__(self, parent, label, row, show=None):
        # StringVar backs the Entry widget (easy get/set)
        self.var = tk.StringVar()
        self.label = tk.Label(parent, text=label)
        self.entry = tk.Entry(parent, textvariable=self.var, show=show)
        # Place the widgets on the provided grid row
        self.label.grid(row=row, column=0, sticky="w")
        self.entry.grid(row=row, column=1, sticky="we", padx=(4, 0))

    def get(self):
        # Return the current text in the entry
        return self.var.get()

    def set(self, v):
        # Set the entry text
        self.var.set(v)


class PagedListFrame(tk.Frame):
    """
    A small listbox with Prev/Next controls for paging results.
    - on_select: callback called when a list item is selected. We pass the
      list index. The caller (controller) may map that index to a global id (pid).
    - update(rows, page, total_pages): refresh visible rows and paging UI.
    - on_prev / on_next: callbacks that views/controllers can set to handle
      the Prev/Next button actions (they are called when buttons are pressed).
    """
    def __init__(self, parent, on_select=None):
        super().__init__(parent)
        self.on_select = on_select
        # Optional callbacks set by the owning view/controller
        self.on_prev = None
        self.on_next = None

        # The visual list of rows
        self.listbox = tk.Listbox(self, height=10)
        self.listbox.pack(fill="both", expand=True)
        # Bind selection event to our handler
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # Navigation bar with Prev / Page label / Next
        nav = tk.Frame(self)
        nav.pack(fill="x")
        self.prev_btn = tk.Button(nav, text="Prev", command=self._prev)
        self.prev_btn.pack(side="left")
        self.page_label = tk.Label(nav, text="Page 0/0")
        self.page_label.pack(side="left", padx=8)
        self.next_btn = tk.Button(nav, text="Next", command=self._next)
        self.next_btn.pack(side="left")

        # Internal state
        self._rows = []
        self._page = 0
        self._total_pages = 0

    def update(self, rows, page, total_pages):
        """
        Replace the listbox contents and refresh paging controls.

        rows: iterable of display strings for this page
        page: zero-based page index currently shown
        total_pages: total number of pages available
        """
        self._rows = rows
        self._page = page
        self._total_pages = total_pages
        # Clear and repopulate listbox
        self.listbox.delete(0, "end")
        for r in rows:
            self.listbox.insert("end", r)
        # Update the page label (human-friendly uses 1-based numbering)
        self.page_label.config(text=f"Page {page+1}/{total_pages if total_pages>0 else 1}")
        # Enable/disable navigation buttons depending on current page
        self.prev_btn.config(state=("normal" if page > 0 else "disabled"))
        self.next_btn.config(state=("normal" if page < total_pages - 1 else "disabled"))

    def _on_select(self, event):
        # Called when user changes selection in the listbox
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if self.on_select:
            # We pass the page-local index; the caller may translate it
            # to a global index or product id as needed.
            self.on_select(idx)

    def _prev(self):
        # Called when Prev button pressed; delegate to on_prev if set.
        if callable(self.on_prev):
            self.on_prev()

    def _next(self):
        # Called when Next button pressed; delegate to on_next if set.
        if callable(self.on_next):
            self.on_next()