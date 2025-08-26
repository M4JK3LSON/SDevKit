# remove_accesses.py
import os
import re
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import Toplevel, messagebox
from tkinter import ttk

class RemoveAccesses:
    """
    UI + logika usuwania <fieldPermissions> z wybranych Profili i Permission Setów.

    Użycie w app.py:
        from remove_accesses import RemoveAccesses
        RemoveAccesses(self.folder_path, self.root).open_ui()
    """

    def __init__(self, project_root: str, tk_root: tk.Tk):
        self.project_root = project_root
        self.tk_root = tk_root
        self.selected_profiles = []
        self.selected_permsets = []
        self.sort_field_permissions = False  # checkbox „Sort?”

    # --------------------------- ENTRY UI ---------------------------

    def open_ui(self):
        """Okno z wyborem plików (Profiles/Permission Sets) + Sort? + Dalej."""
        profiles_path = os.path.join(self.project_root, "force-app", "main", "default", "profiles")
        permissionsets_path = os.path.join(self.project_root, "force-app", "main", "default", "permissionsets")

        profiles_files = []
        permissionset_files = []

        if os.path.isdir(profiles_path):
            profiles_files = [f for f in os.listdir(profiles_path)
                              if os.path.isfile(os.path.join(profiles_path, f))]
        if os.path.isdir(permissionsets_path):
            permissionset_files = [f for f in os.listdir(permissionsets_path)
                                   if os.path.isfile(os.path.join(permissionsets_path, f))]

        if not profiles_files and not permissionset_files:
            messagebox.showerror("Błąd",
                                 "Nie znaleziono plików w 'profiles' ani w 'permissionsets' lub oba foldery nie istnieją.")
            return

        win = Toplevel(self.tk_root)
        win.title("Remove accesses")
        win.geometry("760x500")

        tk.Label(win, text="Select Profiles and Permission Sets to remove field accesses",
                 font=("Arial", 12, "bold")).pack(pady=8)
        tk.Label(win, text="(Ctrl/Shift, to select multiple options)", fg="#555").pack(pady=(0, 5))

        container = tk.Frame(win); container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Profiles
        left = tk.Frame(container); left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        tk.Label(left, text="Profiles" + ("" if os.path.isdir(profiles_path) else " (brak folderu – lista pusta)"),
                 font=("Arial", 11)).pack(anchor="w")
        pf = tk.Frame(left); pf.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        p_scroll = tk.Scrollbar(pf, orient=tk.VERTICAL)
        p_list = tk.Listbox(pf, selectmode=tk.MULTIPLE)
        p_scroll.config(command=p_list.yview); p_list.config(yscrollcommand=p_scroll.set)
        p_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); p_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        for f in sorted(profiles_files):
            p_list.insert(tk.END, f)

        # Permission Sets
        right = tk.Frame(container); right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))
        tk.Label(right, text="Permission Sets" + ("" if os.path.isdir(permissionsets_path) else " (brak folderu – lista pusta)"),
                 font=("Arial", 11)).pack(anchor="w")
        rf = tk.Frame(right); rf.pack(fill=tk.BOTH, expand=True, pady=(5, 0))
        r_scroll = tk.Scrollbar(rf, orient=tk.VERTICAL)
        r_list = tk.Listbox(rf, selectmode=tk.MULTIPLE)
        r_scroll.config(command=r_list.yview); r_list.config(yscrollcommand=r_scroll.set)
        r_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); r_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        for f in sorted(permissionset_files):
            r_list.insert(tk.END, f)

        # Dół
        actions = tk.Frame(win); actions.pack(fill=tk.X, padx=10, pady=10)
        sort_var = tk.BooleanVar(value=False)
        tk.Checkbutton(actions, text="Sort?", variable=sort_var).pack(side=tk.RIGHT)
        tk.Button(actions, text="Select all (Profiles)", command=lambda: p_list.select_set(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Clear all (Profiles)", command=lambda: p_list.select_clear(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Select all (Permission Sets)", command=lambda: r_list.select_set(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Clear all (Permission Sets)", command=lambda: r_list.select_clear(0, tk.END)).pack(side=tk.LEFT, padx=5)

        def go_next():
            self.selected_profiles = [p_list.get(i) for i in p_list.curselection()]
            self.selected_permsets = [r_list.get(i) for i in r_list.curselection()]
            self.sort_field_permissions = sort_var.get()
            if not self.selected_profiles and not self.selected_permsets:
                messagebox.showwarning("Brak wyboru", "Wybierz przynajmniej jeden profil lub permission set.")
                return
            win.destroy()
            self._open_remove_fields_browser()

        tk.Button(actions, text="Next", command=go_next).pack(side=tk.RIGHT, padx=6)

    # ----------------------- LIST & REMOVE UI -----------------------

    def _open_remove_fields_browser(self):
        """Lista wszystkich <fieldPermissions> z wybranych plików, grupowana po pliku; usuwa zaznaczone."""
        profiles_dir = os.path.join(self.project_root, "force-app", "main", "default", "profiles")
        permsets_dir = os.path.join(self.project_root, "force-app", "main", "default", "permissionsets")

        groups = []
        for fname in self.selected_profiles:
            fpath = os.path.join(profiles_dir, fname)
            groups.append((f"Profile: {fname}", fpath, self._list_field_permissions_in_file(fpath)))
        for fname in self.selected_permsets:
            fpath = os.path.join(permsets_dir, fname)
            groups.append((f"Permission Set: {fname}", fpath, self._list_field_permissions_in_file(fpath)))

        total_fields = sum(len(fields) for _, _, fields in groups)
        if total_fields == 0:
            messagebox.showinfo("Info", "Choosen files does not contain any <fieldPermissions> tags.")
            return

        win = Toplevel(self.tk_root)
        win.title("Remove field accesses")
        win.geometry("900x560")

        top = tk.Frame(win); top.pack(fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(top, text="Look for:").pack(side=tk.LEFT, padx=(0, 6))
        search_var = tk.StringVar()
        tk.Entry(top, textvariable=search_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        count_var = tk.StringVar(value=f"Number of all fields: {total_fields}")
        tk.Label(top, textvariable=count_var).pack(side=tk.RIGHT)

        middle = tk.Frame(win); middle.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        scroll = tk.Scrollbar(middle, orient=tk.VERTICAL)
        tree = ttk.Treeview(middle, columns=("field",), show="tree headings", selectmode="extended")
        tree.heading("#0", text="File"); tree.heading("field", text="Field")
        tree.column("#0", width=320, anchor="w"); tree.column("field", width=520, anchor="w")
        tree.configure(yscrollcommand=scroll.set); scroll.config(command=tree.yview)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); scroll.pack(side=tk.RIGHT, fill=tk.Y)

        item2target = {}

        def rebuild_tree(filter_text: str):
            tree.delete(*tree.get_children()); item2target.clear()
            ft = (filter_text or "").lower().strip()
            total = 0
            for label, path, fields in groups:
                f_filtered = [fld for fld in fields if not ft or (ft in fld.lower() or ft in label.lower())]
                if not f_filtered:
                    continue
                parent_id = tree.insert("", tk.END, text=label, values=("—",))
                for fld in f_filtered:
                    iid = tree.insert(parent_id, tk.END, text="", values=(fld,))
                    item2target[iid] = (path, fld)
                    total += 1
            for p in tree.get_children():
                tree.item(p, open=True)
            count_var.set(f"Number of all fields: {total}")

        rebuild_tree("")
        search_var.trace_add("write", lambda *_: rebuild_tree(search_var.get()))

        bottom = tk.Frame(win); bottom.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Button(bottom, text="Select all",
                  command=lambda: [tree.selection_add(i) for i in list(item2target.keys())]).pack(side=tk.LEFT, padx=6)
        tk.Button(bottom, text="Clear all",
                  command=lambda: tree.selection_remove(tree.selection())).pack(side=tk.LEFT, padx=6)

        def do_remove():
            if not tree.selection():
                messagebox.showwarning("Brak wyboru", "Nie wybrałeś żadnych pól do usunięcia.")
                return
            removals = {}
            for iid in tree.selection():
                if iid in item2target:
                    path, fld = item2target[iid]
                    removals.setdefault(path, set()).add(fld)

            changed_any = False
            errors = []
            for path, fields in removals.items():
                try:
                    changed = self._remove_field_permissions_in_file(path, fields,
                                                                    sort_enabled=self.sort_field_permissions)
                    changed_any = changed_any or changed
                except Exception as e:
                    errors.append(f"{os.path.basename(path)}: {e}")

            if changed_any:
                messagebox.showinfo("Wynik", "Usunięto wskazane wpisy <fieldPermissions>.")
            else:
                messagebox.showinfo("Wynik", "Nie znaleziono dopasowanych wpisów do usunięcia.")
            if errors:
                messagebox.showerror("Błędy", "\n".join(errors))
            win.destroy()

        tk.Button(win, text="Remove selected field accesses", command=do_remove).pack(pady=(0, 8))

    # --------------------------- FILE OPS ---------------------------

    def _list_field_permissions_in_file(self, file_path: str):
        """Returns sorted list of <field> tags from <fieldPermissions>"""
        if not os.path.isfile(file_path):
            return []
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            fields = []
            for el in root.iter():
                if self._local(el.tag) == "fieldPermissions":
                    fld = self._child_text_by_local(el, "field")
                    if fld:
                        fields.append(fld)
            return sorted(set(fields), key=lambda s: s.lower())
        except Exception:
            return []

    def _remove_field_permissions_in_file(self, file_path: str, fields_to_remove: set, sort_enabled: bool = False) -> bool:
        """
        Usuwa <fieldPermissions>, których <field> jest w fields_to_remove.
        Jeśli sort_enabled=True, sortuje bezpośrednich potomków po <field>.
        Zwraca True, jeśli plik zmieniono.
        """
        if not os.path.isfile(file_path):
            return False

        tree = ET.parse(file_path)
        root = tree.getroot()

        # Znajdź rodzica i usuń element
        def remove_element(fp):
            for p in root.iter():
                for ch in list(p):
                    if ch is fp:
                        p.remove(fp)
                        return True
            return False

        changed = False
        fps = [el for el in root.iter() if self._local(el.tag) == "fieldPermissions"]
        for fp in list(fps):
            fld = self._child_text_by_local(fp, "field")
            if fld in fields_to_remove:
                if remove_element(fp):
                    changed = True

        if not changed:
            return False

        if sort_enabled:
            children = list(root)
            direct_fps = [el for el in children if self._local(el.tag) == "fieldPermissions"]
            if direct_fps:
                def key_fn(el): return (self._child_text_by_local(el, "field") or "").lower()
                fps_sorted = sorted(direct_fps, key=key_fn)
                others = [el for el in children if self._local(el.tag) != "fieldPermissions"]
                first_idx = min(i for i, el in enumerate(children) if self._local(el.tag) == "fieldPermissions")
                new_children = others[:first_idx] + fps_sorted + others[first_idx:]
                if new_children != list(root):
                    root[:] = new_children

        self._write_pretty_xml(file_path, tree)
        return True

    # --------------------------- XML HELPERS ---------------------------

    @staticmethod
    def _local(tag: str) -> str:
        """Zwraca local-name (bez namespace)."""
        return tag.split('}', 1)[-1] if tag.startswith('{') else tag

    @staticmethod
    def _child_text_by_local(el, local_name: str) -> str:
        """Tekst pierwszego dziecka o danym local-name (namespace-agnostycznie)."""
        for ch in el:
            if RemoveAccesses._local(ch.tag) == local_name:
                return (ch.text or "").strip()
        return ""

    def _write_pretty_xml(self, file_path, tree):
        """Zapis z wymuszoną deklaracją: <?xml version="1.0" encoding="UTF-8"?>"""
        root = tree.getroot()

        # Zwiąż domyślny namespace, żeby uniknąć ns0:
        if root.tag.startswith("{"):
            ns = root.tag.split("}")[0][1:]
            try:
                ET.register_namespace("", ns)
            except Exception:
                pass

        # Uporządkuj wcięcia (Py 3.9+); dla starszych później użyjemy minidom.
        pretty_text = None
        try:
            ET.indent(tree, "    ", level=0)  # Python 3.9+
            # tostring bez deklaracji — sami dołożymy nagłówek
            pretty_text = ET.tostring(root, encoding="utf-8").decode("utf-8")
        except AttributeError:
            # Fallback dla <3.9
            from xml.dom import minidom
            raw = ET.tostring(root, encoding="utf-8")
            dom = minidom.parseString(raw)
            # toprettyxml potrafi dodać swoją deklarację — usuniemy ją regexem niżej
            pretty_text = dom.toprettyxml("  ", encoding="utf-8").decode("utf-8")

        # Usuń ewentualną istniejącą deklarację XML (zostawiamy tylko nasze nagłówki)
        pretty_text = re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', pretty_text, flags=re.IGNORECASE)

        # Zapisz z dokładnie takim nagłówkiem, jak chcesz:
        header = '<?xml version="1.0" encoding="UTF-8"?>\n'
        with open(file_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(header)
            f.write(pretty_text)
