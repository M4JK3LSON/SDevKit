import os
import re
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import Toplevel, messagebox
from tkinter import ttk

class AddAccesses:
    """
    UI + logika dodawania <fieldPermissions> do wybranych Profili i Permission Setów
    na podstawie pól znalezionych w force-app/main/default/objects.

    Użycie w app.py:
        from add_accesses import AddAccesses
        AddAccesses(self.folder_path, self.root).open_ui()
    """

    def __init__(self, project_root: str, tk_root: tk.Tk):
        self.project_root = project_root         # katalog główny projektu (ten z 'force-app')
        self.tk_root = tk_root                   # główne okno Tk
        self.all_fields = []                     # list[(Object, Field)]
        self.selected_profiles = []
        self.selected_permsets = []
        self.sort_field_permissions = False      # sterowane checkboxem „Sort?”

    # --------------------------- ENTRY POINT ---------------------------

    def open_ui(self):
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
            messagebox.showerror(
                "Error",
                "There is no files in 'profiles' and even 'permissionsets' directories or both of them(directories) does not exist."
            )
            return

        self._show_dual_file_selection(
            profiles_files,
            permissionset_files,
            bool(os.path.isdir(profiles_path)),
            bool(os.path.isdir(permissionsets_path)),
        )

    # --------------------------- UI: wybór plików ---------------------------

    def _show_dual_file_selection(self, profiles_files, permissionset_files, has_profiles_dir: bool, has_permsets_dir: bool):
        win = Toplevel(self.tk_root)
        win.title("Choose components")
        win.geometry("760x500")

        header = tk.Label(win, text="Choose components to which the field permissions should be added", font=("Arial", 12, "bold"))
        header.pack(pady=8)

        hint = tk.Label(win, text="(Ctrl/Shift, to select multiple options)", fg="#555")
        hint.pack(pady=(0, 5))

        container = tk.Frame(win)
        container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left column – Profiles
        left = tk.Frame(container)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        prof_label_text = "Profiles"
        if not has_profiles_dir:
            prof_label_text += " (brak folderu – lista pusta)"
        tk.Label(left, text=prof_label_text, font=("Arial", 11)).pack(anchor="w")

        prof_frame = tk.Frame(left)
        prof_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        prof_scroll_y = tk.Scrollbar(prof_frame, orient=tk.VERTICAL)
        prof_listbox = tk.Listbox(prof_frame, selectmode=tk.MULTIPLE)
        prof_scroll_y.config(command=prof_listbox.yview)
        prof_listbox.config(yscrollcommand=prof_scroll_y.set)
        prof_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        prof_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        for f in sorted(profiles_files):
            prof_listbox.insert(tk.END, f)

        # Right column – Permission Sets
        right = tk.Frame(container)
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        perm_label_text = "Permission Sets"
        if not has_permsets_dir:
            perm_label_text += " (brak folderu – lista pusta)"
        tk.Label(right, text=perm_label_text, font=("Arial", 11)).pack(anchor="w")

        perm_frame = tk.Frame(right)
        perm_frame.pack(fill=tk.BOTH, expand=True, pady=(5, 0))

        perm_scroll_y = tk.Scrollbar(perm_frame, orient=tk.VERTICAL)
        perm_listbox = tk.Listbox(perm_frame, selectmode=tk.MULTIPLE)
        perm_scroll_y.config(command=perm_listbox.yview)
        perm_listbox.config(yscrollcommand=perm_scroll_y.set)
        perm_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        perm_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        for f in sorted(permissionset_files):
            perm_listbox.insert(tk.END, f)

        # Action buttons + Sort? checkbox
        btns = tk.Frame(win)
        btns.pack(fill=tk.X, padx=10, pady=10)

        def select_all(lb: tk.Listbox):
            lb.select_set(0, tk.END)

        def clear_all(lb: tk.Listbox):
            lb.select_clear(0, tk.END)

        tk.Button(btns, text="Select all (Profiles)", command=lambda: select_all(prof_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Clear all (Profiles)", command=lambda: clear_all(prof_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Select all (Permission Sets)", command=lambda: select_all(perm_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Clear all (Permission Sets)", command=lambda: clear_all(perm_listbox)).pack(side=tk.LEFT, padx=5)

        sort_var = tk.BooleanVar(value=False)  # default: do not sort on save
        sort_cb = tk.Checkbutton(btns, text="Sort component?", variable=sort_var)
        sort_cb.pack(side=tk.RIGHT)

        def confirm_selection():
            self.selected_profiles = [prof_listbox.get(i) for i in prof_listbox.curselection()]
            self.selected_permsets = [perm_listbox.get(i) for i in perm_listbox.curselection()]
            self.sort_field_permissions = sort_var.get()

            win.destroy()
            self._open_fields_browser()  # next window: choose fields

        tk.Button(win, text="Next", command=confirm_selection).pack(pady=(0, 10))

    # ----- Fields browser (objects) with search and save -----

    def _open_fields_browser(self):
        objects_path = os.path.join(self.project_root, "force-app", "main", "default", "objects")
        if not os.path.isdir(objects_path):
            messagebox.showerror("Błąd", "Nie znaleziono folderu 'force-app/main/default/objects'.")
            return

        # Collect all fields
        self.all_fields = self._scan_object_fields(objects_path)
        if not self.all_fields:
            messagebox.showinfo("Informacja", "Nie znaleziono żadnych pól w folderze 'objects'.")
            return

        win = Toplevel(self.tk_root)
        win.title("Select fields")
        win.geometry("880x560")

        top = tk.Frame(win)
        top.pack(fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(top, text="Look for:", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 6))
        search_var = tk.StringVar()
        search_entry = tk.Entry(top, textvariable=search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # info = tk.Label(top, text="(Zaznacz wiersze pól; Ctrl/Shift do wielokrotnego wyboru)")
        # info.pack(side=tk.RIGHT)

        count_var = tk.StringVar(value=f"Number of all fields: {len(self.all_fields)}")

        middle = tk.Frame(win)
        middle.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        # Tree: Object -> Field
        tree_scroll_y = tk.Scrollbar(middle, orient=tk.VERTICAL)
        tree = ttk.Treeview(middle, columns=("field",), show="tree headings", selectmode="extended")
        tree.heading("#0", text="Obiekt")
        tree.heading("field", text="Pole")
        tree.column("#0", width=260, anchor="w")
        tree.column("field", width=520, anchor="w")
        tree.configure(yscrollcommand=tree_scroll_y.set)
        tree_scroll_y.config(command=tree.yview)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        # Map of tree item id -> (obj, field) for field rows only
        item2of = {}

        def rebuild_tree(filter_text: str):
            tree.delete(*tree.get_children())
            item2of.clear()
            ft = (filter_text or "").lower().strip()
            if ft:
                data = [(o, f) for o, f in self.all_fields if ft in o.lower() or ft in f.lower()]
            else:
                data = list(self.all_fields)
            data.sort(key=lambda t: (t[0].lower(), t[1].lower()))
            current_parent = None
            current_obj = None
            for obj, fld in data:
                if obj != current_obj:
                    current_obj = obj
                    current_parent = tree.insert("", tk.END, text=obj, values=("—",))
                item_id = tree.insert(current_parent, tk.END, text="", values=(fld,))
                item2of[item_id] = (obj, fld)
            # expand groups
            for item in tree.get_children():
                tree.item(item, open=True)
            count_var.set(f"Liczba pól: {len(data)}")

        rebuild_tree("")
        search_var.trace_add("write", lambda *_: rebuild_tree(search_var.get()))

        bottom = tk.Frame(win)
        bottom.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Label(bottom, textvariable=count_var).pack(side=tk.LEFT)

        def select_all_fields():
            for item in item2of.keys():
                tree.selection_add(item)

        def clear_selection():
            tree.selection_remove(tree.selection())

        tk.Button(bottom, text="Select all fields", command=select_all_fields).pack(side=tk.LEFT, padx=6)
        tk.Button(bottom, text="Clear all selected", command=clear_selection).pack(side=tk.LEFT, padx=6)

        def save_and_apply():
            selected = []
            for item in tree.selection():
                if item in item2of:
                    selected.append(item2of[item])
            if not selected:
                messagebox.showwarning("Brak wyboru", "Nie wybrałeś żadnych pól.")
                return
            win.destroy()
            self._apply_field_permissions(selected)

        tk.Button(win, text="Add accesses", command=save_and_apply).pack(pady=(0, 10))

    # ---------------- XML logic: add/sort <fieldPermissions> ----------------

    def _apply_field_permissions(self, selected_fields):
        """Apply field permissions to chosen Profiles and Permission Sets."""
        # Build list of full field names: Object.Field
        full_fields = sorted({f"{obj}.{fld}" for obj, fld in selected_fields}, key=lambda s: s.lower())

        profiles_dir = os.path.join(self.project_root, "force-app", "main", "default", "profiles")
        permsets_dir = os.path.join(self.project_root, "force-app", "main", "default", "permissionsets")

        changed_files = []
        errors = []

        for fname in self.selected_profiles:
            fpath = os.path.join(profiles_dir, fname)
            try:
                changed = self._upsert_field_permissions_in_file(fpath, full_fields, sort_enabled=self.sort_field_permissions)
                if changed:
                    changed_files.append(fpath)
            except Exception as e:
                errors.append(f"Profile {fname}: {e}")

        for fname in self.selected_permsets:
            fpath = os.path.join(permsets_dir, fname)
            try:
                changed = self._upsert_field_permissions_in_file(fpath, full_fields, sort_enabled=self.sort_field_permissions)
                if changed:
                    changed_files.append(fpath)
            except Exception as e:
                errors.append(f"Permission Set {fname}: {e}")

        msg_parts = []
        if changed_files:
            msg_parts.append("Zaktualizowano pliki:\n- " + "\n- ".join(changed_files))
        else:
            msg_parts.append("Nie wprowadzono zmian (wszystkie wpisy już istniały).")
        if errors:
            msg_parts.append("Błędy:\n- " + "\n- ".join(errors))

        messagebox.showinfo("Wynik operacji", "\n\n".join(msg_parts))

    def _recompute_fp_positions(self, root):
        """Return list of tuples (index, element, field_text) for direct child <fieldPermissions> under root."""
        res = []
        for idx, el in enumerate(list(root)):
            if self._local(el.tag) == "fieldPermissions":
                fld_val = self._child_text_by_local(el, "field")
                res.append((idx, el, fld_val))
        return res

    def _upsert_field_permissions_in_file(self, file_path: str, full_fields: list, sort_enabled: bool = True) -> bool:
        """
        Upsert <fieldPermissions> entries for given full_fields (Object.Field).
        Always computes the alphabetical order by <field> in memory.
        If sort_enabled is True: save with fully sorted block.
        If sort_enabled is False: keep existing order, but insert new entries at the correct
        alphabetical position instead of appending to the end.
        Return True if the file changed.
        """
        if not os.path.isfile(file_path):
            raise FileNotFoundError("File doesn't exist.")

        tree = ET.parse(file_path)
        root = tree.getroot()

        # Namespace (if present) - keep declaration as-is
        ns = None
        if root.tag.startswith("{"):
            ns = root.tag.split("}")[0][1:]
            ET.register_namespace("", ns)

        def tag(name):
            return f"{{{ns}}}{name}" if ns else name

        # Index current fieldPermissions (direct children)
        fp_positions = self._recompute_fp_positions(root)
        existing_by_field = {fld.lower(): el for _, el, fld in fp_positions if fld}

        changed = False

        # Update existing / collect new
        new_fields = []
        for ff in sorted(full_fields, key=lambda s: s.lower()):
            key = ff.lower()
            if key in existing_by_field:
                fp = existing_by_field[key]
                need_update = False
                rd = None
                ed = None
                for ch in fp:
                    if self._local(ch.tag) == "readable":
                        rd = ch
                    elif self._local(ch.tag) == "editable":
                        ed = ch
                if rd is None:
                    rd = ET.Element(tag("readable")); fp.append(rd); need_update = True
                if ed is None:
                    ed = ET.Element(tag("editable")); fp.append(ed); need_update = True
                if (rd.text or "").lower() != "true":
                    rd.text = "true"; need_update = True
                if (ed.text or "").lower() != "true":
                    ed.text = "true"; need_update = True
                if need_update:
                    changed = True
            else:
                new_fields.append(ff)

        # Insert new entries at proper alphabetical positions (no global sort yet)
        for ff in new_fields:
            fp = ET.Element(tag("fieldPermissions"))
            ed = ET.SubElement(fp, tag("editable")); ed.text = "true"
            fld = ET.SubElement(fp, tag("field")); fld.text = ff
            rd = ET.SubElement(fp, tag("readable")); rd.text = "true"

            fp_positions = self._recompute_fp_positions(root)
            inserted = False
            ff_lc = ff.lower()
            for idx, el, fld_text in fp_positions:
                if (fld_text or "").lower() > ff_lc:
                    root.insert(idx, fp)
                    inserted = True
                    break
            if not inserted:
                if fp_positions:
                    last_idx = fp_positions[-1][0]
                    root.insert(last_idx + 1, fp)
                else:
                    root.append(fp)
            changed = True

        # If sorting enabled, rewrite the block fully sorted
        if sort_enabled:
            children = list(root)
            fp_elements = [el for el in children if self._local(el.tag) == "fieldPermissions"]

            def field_key(fp_el):
                return (self._child_text_by_local(fp_el, "field") or "").lower()

            fp_elements_sorted = sorted(fp_elements, key=field_key)

            if fp_positions:
                start = min(pos for pos, _, _ in fp_positions) if fp_positions else len(children)
                children_wo_fp = [el for el in children if self._local(el.tag) != "fieldPermissions"]
                new_children = children_wo_fp[:start] + fp_elements_sorted + children_wo_fp[start:]
            else:
                others = [el for el in children if self._local(el.tag) != "fieldPermissions"]
                new_children = others + fp_elements_sorted

            if [el for el in list(root)] != new_children:
                root[:] = new_children
                changed = True

        if changed:
            self._write_pretty_xml(file_path, tree)
        return changed

    # --------------------------- XML HELPERS ---------------------------

    @staticmethod
    def _local(tag: str) -> str:
        """Return local-name of a tag (strip namespace)."""
        return tag.split('}', 1)[-1] if tag.startswith('{') else tag

    @staticmethod
    def _child_text_by_local(el, local_name: str) -> str:
        """Return text of first child with given local-name (namespace-agnostic)."""
        for ch in el:
            if AddAccesses._local(ch.tag) == local_name:
                return (ch.text or "").strip()
        return ""

    def _write_pretty_xml(self, file_path, tree):
        root = tree.getroot()

        # Avoid using ns0 as a default namespace for tags
        if root.tag.startswith("{"):
            ns = root.tag.split("}")[0][1:]
            try:
                ET.register_namespace("", ns)
            except Exception:
                pass

        # Adjust idents in the final XML
        pretty_text = None
        try:
            ET.indent(tree, "    ", level=0)  # Python 3.9+
            pretty_text = ET.tostring(root, encoding="utf-8").decode("utf-8")
        except AttributeError:
            # Fallback for Python <3.9
            from xml.dom import minidom
            raw = ET.tostring(root, encoding="utf-8")
            dom = minidom.parseString(raw)
            # Removing possible header declaration from toprettyxml
            pretty_text = dom.toprettyxml("  ", encoding="utf-8").decode("utf-8")

        # Remove generated file header with single quotes for 'xml' tag attributes'
        pretty_text = re.sub(r'^\s*<\?xml[^>]*\?>\s*', '', pretty_text, flags=re.IGNORECASE)

        # Saving with the desired header of XML file
        header = '<?xml version="1.0" encoding="UTF-8"?>\n'
        with open(file_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(header)
            f.write(pretty_text)

    # ----- scan fields from objects -----

    def _scan_object_fields(self, objects_path: str):
        """Return list of (object_name, field_name) from files objects/<Object>/fields/<Field>.field-meta.xml."""
        result = []
        try:
            object_dirs = [d for d in os.listdir(objects_path) if os.path.isdir(os.path.join(objects_path, d))]
        except Exception:
            object_dirs = []

        for obj_dir in object_dirs:
            fields_dir = os.path.join(objects_path, obj_dir, "fields")
            if not os.path.isdir(fields_dir):
                continue
            try:
                field_files = [
                    f for f in os.listdir(fields_dir)
                    if os.path.isfile(os.path.join(fields_dir, f)) and f.endswith(".field-meta.xml")
                ]
            except Exception:
                field_files = []

            for fname in field_files:
                path = os.path.join(fields_dir, fname)
                field_name = self._extract_field_name(path)
                if not field_name:
                    field_name = fname.replace(".field-meta.xml", "")
                result.append((obj_dir, field_name))

        return result

    @staticmethod
    def _extract_field_name(xml_path: str) -> str:
        """Try to read <fullName> from field XML; fall back to file name (namespace-agnostic)."""
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            for elem in root.iter():
                if AddAccesses._local(elem.tag) == "fullName" and elem.text:
                    return elem.text.strip()
        except Exception:
            pass
        return ""