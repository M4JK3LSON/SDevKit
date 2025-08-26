import os
import xml.etree.ElementTree as ET
import tkinter as tk
from tkinter import messagebox, Toplevel
from tkinter import ttk
from package_xml_generator import PackageXmlGenerator
from profile_converter import ProfileConverter
from add_accesses import AddAccesses
from remove_accesses import RemoveAccesses

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("SDevKit")

        self.folder_path = ""  # base path after validation
        self.all_fields = []     # list of tuples: (Object, Field)
        self.selected_profiles = []
        self.selected_permsets = []
        self.sort_field_permissions = False  # set by the Sort? checkbox

        self.input_frame = tk.Frame(root)
        self.input_frame.pack(pady=20)

        self.path_label = tk.Label(self.input_frame, text="Path to the directory:")
        self.path_label.pack(side=tk.LEFT, padx=5)

        self.path_entry = tk.Entry(self.input_frame, width=50)
        self.path_entry.pack(side=tk.LEFT, padx=5)

        self.submit_button = tk.Button(root, text="Confirm", command=self.check_path)
        self.submit_button.pack(pady=10)

        self.menu_frame = None

    # --------------------------- ENTRY / MENU ---------------------------

    def check_path(self):
        folder_path = self.path_entry.get().strip()

        if not os.path.isdir(folder_path):
            messagebox.showerror("Error", "Provided path does not exist or is not a directory.")
            return

        force_app_path = os.path.join(folder_path, "force-app")
        if not os.path.isdir(force_app_path):
            messagebox.showerror("Error", "Directory does not contain 'force-app' sub-directory.")
            return

        self.folder_path = folder_path
        self.show_menu_buttons()

    def show_menu_buttons(self):
        if self.menu_frame:
            return

        self.menu_frame = tk.Frame(self.root)
        self.menu_frame.pack(pady=20)

        tk.Button(self.menu_frame, text="Generating package.xml", width=30, command=self.on_generate_package_xml).pack(pady=5)
        tk.Button(self.menu_frame, text="Profile conversion", width=30, command=self.open_profile_converter).pack(pady=5)
        tk.Button(self.menu_frame, text="Add accesses", width=30, command=lambda: AddAccesses(self.folder_path, self.root).open_ui()).pack(pady=5)
        tk.Button(self.menu_frame, text="Remove accesses", width=30, command=lambda: RemoveAccesses(self.folder_path, self.root).open_ui()).pack(pady=5)

    # --------------------------- BUTTONS ACTIONS ---------------------------
    # ---------- GENERATE PACKAGE.XML ------------
    def on_generate_package_xml(self):
        from tkinter import messagebox
        if not self.folder_path:
            messagebox.showwarning("Uwaga", "Najpierw wskaż folder projektu i kliknij 'Zatwierdź'.")
            return
        try:
            out_path = PackageXmlGenerator.generate_to(self.folder_path, api_version="60.0")
            messagebox.showinfo("Gotowe", f"Wygenerowano package.xml:\n{out_path}")
        except Exception as e:
            messagebox.showerror("Błąd", f"Nie udało się wygenerować package.xml:\n{e}")

    # ---------- PROFILE CONVERSION ------------
    def open_profile_converter(self):
        if not self.folder_path:
            messagebox.showwarning("Uwaga", "Najpierw wskaż folder projektu i kliknij 'Zatwierdź'.")
            return
        try:
            conv = ProfileConverter(self.folder_path, self.root)  # project_root, tk_root
            conv.open_ui()
        except Exception as e:
            messagebox.showerror("Błąd", f"Nie udało się otworzyć konwertera profili:\n{e}")
















    # ---------- PROFILE CONVERSION ------------

    # --------------------------- ADD ACCESSES ---------------------------

    def add_accesses(self):
        profiles_path = os.path.join(self.folder_path, "force-app", "main", "default", "profiles")
        permissionsets_path = os.path.join(self.folder_path, "force-app", "main", "default", "permissionsets")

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
                "Błąd",
                "Nie znaleziono plików w 'profiles' ani w 'permissionsets' lub oba foldery nie istnieją."
            )
            return

        self.show_dual_file_selection(
            profiles_files,
            permissionset_files,
            bool(os.path.isdir(profiles_path)),
            bool(os.path.isdir(permissionsets_path)),
        )

    def show_dual_file_selection(self, profiles_files, permissionset_files, has_profiles_dir: bool, has_permsets_dir: bool):
        win = Toplevel(self.root)
        win.title("Wybierz pliki")
        win.geometry("760x500")

        header = tk.Label(win, text="Wybierz pliki do dodania dostępu", font=("Arial", 12, "bold"))
        header.pack(pady=8)

        hint = tk.Label(win, text="(Ctrl/Shift, aby zaznaczyć wiele pozycji)", fg="#555")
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

        tk.Button(btns, text="Zaznacz wszystko (Profiles)", command=lambda: select_all(prof_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Wyczyść (Profiles)", command=lambda: clear_all(prof_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Zaznacz wszystko (Permission Sets)", command=lambda: select_all(perm_listbox)).pack(side=tk.LEFT, padx=5)
        tk.Button(btns, text="Wyczyść (Permission Sets)", command=lambda: clear_all(perm_listbox)).pack(side=tk.LEFT, padx=5)

        sort_var = tk.BooleanVar(value=False)  # default: do not sort on save
        sort_cb = tk.Checkbutton(btns, text="Sort?", variable=sort_var)
        sort_cb.pack(side=tk.RIGHT)

        def confirm_selection():
            self.selected_profiles = [prof_listbox.get(i) for i in prof_listbox.curselection()]
            self.selected_permsets = [perm_listbox.get(i) for i in perm_listbox.curselection()]
            self.sort_field_permissions = sort_var.get()

            win.destroy()
            self.open_fields_browser()  # next window: choose fields

        tk.Button(win, text="Dalej", command=confirm_selection).pack(pady=(0, 10))

    # ----- Fields browser (objects) with search and save -----
    def open_fields_browser(self):
        objects_path = os.path.join(self.folder_path, "force-app", "main", "default", "objects")
        if not os.path.isdir(objects_path):
            messagebox.showerror("Błąd", "Nie znaleziono folderu 'force-app/main/default/objects'.")
            return

        # Collect all fields
        self.all_fields = self._scan_object_fields(objects_path)
        if not self.all_fields:
            messagebox.showinfo("Informacja", "Nie znaleziono żadnych pól w folderze 'objects'.")
            return

        win = Toplevel(self.root)
        win.title("Wybierz pola (objects)")
        win.geometry("880x560")

        top = tk.Frame(win)
        top.pack(fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(top, text="Szukaj:", font=("Arial", 10)).pack(side=tk.LEFT, padx=(0, 6))
        search_var = tk.StringVar()
        search_entry = tk.Entry(top, textvariable=search_var)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)

        info = tk.Label(top, text="(Zaznacz wiersze pól; Ctrl/Shift do wielokrotnego wyboru)")
        info.pack(side=tk.RIGHT)

        count_var = tk.StringVar(value=f"Liczba pól: {len(self.all_fields)}")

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
            ft = filter_text.lower().strip()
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

        tk.Button(bottom, text="Zaznacz wszystkie pola", command=select_all_fields).pack(side=tk.LEFT, padx=6)
        tk.Button(bottom, text="Wyczyść zaznaczenie", command=clear_selection).pack(side=tk.LEFT, padx=6)

        def save_and_apply():
            selected = []
            for item in tree.selection():
                if item in item2of:
                    selected.append(item2of[item])
            if not selected:
                messagebox.showwarning("Brak wyboru", "Nie wybrałeś żadnych pól.")
                return
            win.destroy()
            self.apply_field_permissions(selected)

        tk.Button(win, text="Zapisz zmiany (dodaj fieldPermissions)", command=save_and_apply).pack(pady=(0, 10))

    # ---------------- XML logic: add/sort <fieldPermissions> ----------------

    def apply_field_permissions(self, selected_fields):
        """Apply field permissions to chosen Profiles and Permission Sets."""
        # Build list of full field names: Object.Field
        full_fields = sorted({f"{obj}.{fld}" for obj, fld in selected_fields}, key=lambda s: s.lower())

        profiles_dir = os.path.join(self.folder_path, "force-app", "main", "default", "profiles")
        permsets_dir = os.path.join(self.folder_path, "force-app", "main", "default", "permissionsets")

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
            raise FileNotFoundError("Plik nie istnieje.")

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

    # --------------------------- REMOVE ACCESSES ---------------------------

    def remove_accesses(self):
        """Start: pick Profiles & Permission Sets to remove fieldPermissions from."""
        profiles_path = os.path.join(self.folder_path, "force-app", "main", "default", "profiles")
        permissionsets_path = os.path.join(self.folder_path, "force-app", "main", "default", "permissionsets")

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
                "Błąd",
                "Nie znaleziono plików w 'profiles' ani w 'permissionsets' lub oba foldery nie istnieją."
            )
            return

        win = Toplevel(self.root)
        win.title("Wybierz pliki (Remove)")
        win.geometry("760x500")

        tk.Label(win, text="Wybierz Profile i Permission Sets do usunięcia dostępów",
                 font=("Arial", 12, "bold")).pack(pady=8)
        tk.Label(win, text="(Ctrl/Shift, aby zaznaczyć wiele pozycji)", fg="#555").pack(pady=(0, 5))

        container = tk.Frame(win); container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Profiles
        left = tk.Frame(container); left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        tk.Label(left, text="Profiles" + ("" if os.path.isdir(profiles_path) else " (brak folderu – lista pusta)"),
                 font=("Arial", 11)).pack(anchor="w")
        pf = tk.Frame(left); pf.pack(fill=tk.BOTH, expand=True, pady=(5,0))
        p_scroll = tk.Scrollbar(pf, orient=tk.VERTICAL)
        p_list  = tk.Listbox(pf, selectmode=tk.MULTIPLE)
        p_scroll.config(command=p_list.yview); p_list.config(yscrollcommand=p_scroll.set)
        p_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); p_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        for f in sorted(profiles_files): p_list.insert(tk.END, f)

        # Permission Sets
        right = tk.Frame(container); right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5,0))
        tk.Label(right, text="Permission Sets" + ("" if os.path.isdir(permissionsets_path) else " (brak folderu – lista pusta)"),
                 font=("Arial", 11)).pack(anchor="w")
        rf = tk.Frame(right); rf.pack(fill=tk.BOTH, expand=True, pady=(5,0))
        r_scroll = tk.Scrollbar(rf, orient=tk.VERTICAL)
        r_list  = tk.Listbox(rf, selectmode=tk.MULTIPLE)
        r_scroll.config(command=r_list.yview); r_list.config(yscrollcommand=r_scroll.set)
        r_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True); r_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        for f in sorted(permissionset_files): r_list.insert(tk.END, f)

        # Bottom actions
        actions = tk.Frame(win); actions.pack(fill=tk.X, padx=10, pady=10)
        sort_var = tk.BooleanVar(value=False)
        tk.Checkbutton(actions, text="Sort?", variable=sort_var).pack(side=tk.RIGHT)
        tk.Button(actions, text="Zaznacz wszystko (Profiles)", command=lambda: p_list.select_set(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Wyczyść (Profiles)", command=lambda: p_list.select_clear(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Zaznacz wszystko (Permission Sets)", command=lambda: r_list.select_set(0, tk.END)).pack(side=tk.LEFT, padx=5)
        tk.Button(actions, text="Wyczyść (Permission Sets)", command=lambda: r_list.select_clear(0, tk.END)).pack(side=tk.LEFT, padx=5)

        def go_next():
            self.selected_profiles  = [p_list.get(i) for i in p_list.curselection()]
            self.selected_permsets  = [r_list.get(i) for i in r_list.curselection()]
            self.sort_field_permissions = sort_var.get()
            if not self.selected_profiles and not self.selected_permsets:
                messagebox.showwarning("Brak wyboru", "Wybierz przynajmniej jeden profil lub permission set.")
                return
            win.destroy()
            self._open_remove_fields_browser()

        tk.Button(actions, text="Dalej", command=go_next).pack(side=tk.RIGHT, padx=6)

    def _list_field_permissions_in_file(self, file_path: str):
        """
        Return a sorted list of values from <field> inside all <fieldPermissions> elements in file.
        Namespace-agnostic and scans the whole tree.
        """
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

    def _open_remove_fields_browser(self):
        """Build a tree of fields grouped by selected Profile/Permission Set and let user remove them."""
        profiles_dir = os.path.join(self.folder_path, "force-app", "main", "default", "profiles")
        permsets_dir = os.path.join(self.folder_path, "force-app", "main", "default", "permissionsets")

        # Build data: mapping (label, path) -> [fields]
        groups = []
        for fname in self.selected_profiles:
            fpath = os.path.join(profiles_dir, fname)
            groups.append((f"Profile: {fname}", fpath, self._list_field_permissions_in_file(fpath)))
        for fname in self.selected_permsets:
            fpath = os.path.join(permsets_dir, fname)
            groups.append((f"Permission Set: {fname}", fpath, self._list_field_permissions_in_file(fpath)))

        # If no fields at all, abort
        total_fields = sum(len(fields) for _, _, fields in groups)
        if total_fields == 0:
            messagebox.showinfo("Informacja", "Wybrane pliki nie zawierają żadnych wpisów <fieldPermissions>.")
            return

        win = Toplevel(self.root)
        win.title("Usuń dostępy do pól")
        win.geometry("900x560")

        top = tk.Frame(win)
        top.pack(fill=tk.X, padx=10, pady=(10, 6))
        tk.Label(top, text="Szukaj:").pack(side=tk.LEFT, padx=(0, 6))
        search_var = tk.StringVar()
        tk.Entry(top, textvariable=search_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        count_var = tk.StringVar(value=f"Liczba pól: {total_fields}")
        tk.Label(top, textvariable=count_var).pack(side=tk.RIGHT)

        middle = tk.Frame(win)
        middle.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        tree_scroll_y = tk.Scrollbar(middle, orient=tk.VERTICAL)
        tree = ttk.Treeview(middle, columns=("field",), show="tree headings", selectmode="extended")
        tree.heading("#0", text="Plik")
        tree.heading("field", text="Pole")
        tree.column("#0", width=320, anchor="w")
        tree.column("field", width=520, anchor="w")
        tree.configure(yscrollcommand=tree_scroll_y.set)
        tree_scroll_y.config(command=tree.yview)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll_y.pack(side=tk.RIGHT, fill=tk.Y)

        # Map selected rows to (file_path, field)
        item2target = {}

        def rebuild_tree(filter_text: str):
            tree.delete(*tree.get_children())
            item2target.clear()
            ft = filter_text.lower().strip()
            total = 0
            for label, path, fields in groups:
                # Apply filter to fields
                if ft:
                    f_filtered = [fld for fld in fields if ft in fld.lower() or ft in label.lower()]
                else:
                    f_filtered = list(fields)
                if not f_filtered:
                    continue
                parent_id = tree.insert("", tk.END, text=label, values=("—",))
                for fld in f_filtered:
                    item_id = tree.insert(parent_id, tk.END, text="", values=(fld,))
                    item2target[item_id] = (path, fld)
                    total += 1
            for p in tree.get_children():
                tree.item(p, open=True)
            count_var.set(f"Liczba pól: {total}")

        rebuild_tree("")
        search_var.trace_add("write", lambda *_: rebuild_tree(search_var.get()))

        # Actions
        bottom = tk.Frame(win)
        bottom.pack(fill=tk.X, padx=10, pady=(0, 10))

        tk.Button(bottom, text="Zaznacz wszystkie",
                  command=lambda: [tree.selection_add(i) for i in list(item2target.keys())]).pack(side=tk.LEFT, padx=6)
        tk.Button(bottom, text="Wyczyść zaznaczenie",
                  command=lambda: tree.selection_remove(tree.selection())).pack(side=tk.LEFT, padx=6)

        def do_remove():
            if not tree.selection():
                messagebox.showwarning("Brak wyboru", "Nie wybrałeś żadnych pól do usunięcia.")
                return
            # Collect removals per file
            removals = {}
            for item in tree.selection():
                if item in item2target:
                    path, fld = item2target[item]
                    removals.setdefault(path, set()).add(fld)
            changed_any = False
            errors = []
            for path, fields in removals.items():
                try:
                    changed = self._remove_field_permissions_in_file(path, fields, sort_enabled=self.sort_field_permissions)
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

        tk.Button(win, text="Remove", command=do_remove).pack(pady=(0, 8))

    def _remove_field_permissions_in_file(self, file_path: str, fields_to_remove: set, sort_enabled: bool = False) -> bool:
        """
        Remove <fieldPermissions> entries whose <field> matches any in fields_to_remove.
        Namespace-agnostic. If sort_enabled is True, sort remaining direct-child <fieldPermissions> by <field>.
        Return True if file changed.
        """
        if not os.path.isfile(file_path):
            return False

        tree = ET.parse(file_path)
        root = tree.getroot()

        # find parent "manually" because ElementTree doesn't keep parent pointers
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
            # sort only direct children so the block remains coherent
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
        """Return local-name of a tag (strip namespace)."""
        return tag.split('}', 1)[-1] if tag.startswith('{') else tag

    @staticmethod
    def _child_text_by_local(el, local_name: str) -> str:
        """Return text of first child with given local-name (namespace-agnostic)."""
        for ch in el:
            # Using static method call to avoid bound vs unbound inside staticmethod
            if App._local(ch.tag) == local_name:
                return (ch.text or "").strip()
        return ""

    def _write_pretty_xml(self, file_path, tree):
        # Upewnij się, że domyślny namespace jest zbindowany do pustego prefiksu (bez ns0)
        root = tree.getroot()
        ns = None
        if root.tag.startswith("{"):
            ns = root.tag.split("}")[0][1:]
            try:
                ET.register_namespace("", ns)  # <- kluczowe: wiążemy default xmlns bez prefiksu
            except Exception:
                pass

        # Ładne wcięcia (Py 3.9+)
        try:
            ET.indent(tree, space="    ", level=0)
            tree.write(file_path, encoding="utf-8", xml_declaration=True)
            return
        except AttributeError:
            pass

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
        """Try to read <fullName> from field XML; fall back to file name."""
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            # search without assuming namespace
            for elem in root.iter():
                if App._local(elem.tag) == "fullName" and elem.text:
                    return elem.text.strip()
        except Exception:
            pass
        return ""

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
