import os
import re
import xml.etree.ElementTree as ET
from copy import deepcopy
import tkinter as tk
from tkinter import Toplevel, messagebox

class ProfileConverter:
    """
    Konwerter Profili → Permission Sety (UI + logika).
    Użycie:
        pc = ProfileConverter(project_root, tk_root)
        pc.open_ui()
    """
    METADATA_NS = "http://soap.sforce.com/2006/04/metadata"

    # wspierane tagi w Profile → grupy (metadataType)
    SUPPORTED_TAGS = {
        "Classes": "classAccesses",
        "Fields": "fieldPermissions",
        "Objects": "objectPermissions",
        "UserAccesses": "userPermissions",
        "CustomPermissions": "customPermissions",
    }

    def __init__(self, project_root: str, tk_root: tk.Tk):
        self.project_root = project_root
        self.tk_root = tk_root
        ET.register_namespace("", self.METADATA_NS)

    # ============================ UI ============================

    def open_ui(self):
        """Otwiera okno z listą profili + 2 przyciski generowania."""
        profiles_dir = os.path.join(self.project_root, "force-app", "main", "default", "profiles")
        if not os.path.isdir(profiles_dir):
            messagebox.showerror("Błąd", f"Nie znaleziono folderu: {profiles_dir}")
            return

        profiles = self._list_profiles(profiles_dir)
        if not profiles:
            messagebox.showinfo("Informacja", "Folder 'profiles' nie zawiera plików profili.")
            return

        win = Toplevel(self.tk_root)
        win.title("Profiles → Permission Sets Converter")
        win.geometry("700x480")

        tk.Label(win, text="Choose Profiles to convert", font=("Arial", 12, "bold")).pack(pady=(10, 6))
        tk.Label(win, text="(Ctrl/Shift, to select multiple options)").pack(pady=(0, 6))

        frame = tk.Frame(win); frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        scroll = tk.Scrollbar(frame, orient=tk.VERTICAL)
        listbox = tk.Listbox(frame, selectmode=tk.MULTIPLE)
        scroll.config(command=listbox.yview); listbox.config(yscrollcommand=scroll.set)
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        for f in sorted(profiles):
            listbox.insert(tk.END, f)

        btns = tk.Frame(win); btns.pack(fill=tk.X, padx=10, pady=(0, 10))
        tk.Button(btns, text="Select all", command=lambda: listbox.select_set(0, tk.END)).pack(side=tk.LEFT, padx=4)
        tk.Button(btns, text="Clear all", command=lambda: listbox.select_clear(0, tk.END)).pack(side=tk.LEFT, padx=4)

        actions = tk.Frame(win); actions.pack(fill=tk.X, padx=10, pady=(0, 12))
        tk.Button(actions, text="Generate in Mirror mode",
                  command=lambda: self._generate(listbox, mode="mirror", parent=win)).pack(side=tk.RIGHT, padx=6)
        tk.Button(actions, text="Generate in Hybrid mode",
                  command=lambda: self._generate(listbox, mode="hybrid", parent=win)).pack(side=tk.RIGHT, padx=6)

    # ======================== CORE LOGIC ========================

    def _generate(self, listbox: tk.Listbox, mode: str, parent: Toplevel):
        """mode: 'mirror' | 'hybrid'"""
        sel = [listbox.get(i) for i in listbox.curselection()]
        if not sel:
            messagebox.showwarning("No items selected", "Select at least one profile from the list.")
            return

        try:
            results = []
            for prof_file in sel:
                r = self._process_one_profile(prof_file, mode)
                results.append(r)
            summary = "\n".join(results)
            messagebox.showinfo("Finished", summary)
            parent.destroy()
        except Exception as e:
            messagebox.showerror("Błąd", str(e))

    def _process_one_profile(self, profile_filename: str, mode: str) -> str:
        profiles_dir = os.path.join(self.project_root, "force-app", "main", "default", "profiles")
        perms_dir = os.path.join(self.project_root, "force-app", "main", "default", "permissionsets")
        os.makedirs(perms_dir, exist_ok=True)

        prof_path = os.path.join(profiles_dir, profile_filename)
        if not os.path.isfile(prof_path):
            raise FileNotFoundError(f"Profile's file not found: {prof_path}")

        tree = ET.parse(prof_path)
        root = tree.getroot()
        ns = self._root_ns(root)
        if ns:
            ET.register_namespace("", ns)

        # wytnij sekcje
        extracted = self._extract_supported_blocks(root)
        removed_any = self._remove_supported_blocks(root)
        if removed_any:
            self._write_pretty_xml(prof_path, ET.ElementTree(root))

        profile_name = self._profile_name_from_filename(profile_filename)
        # header z licencją/hasActivationRequired; label i tak nadpiszemy per-plik
        header_base = self._extract_profile_header(root, fallback_label=profile_name)

        created_files = []

        if mode == "mirror":
            ps_name = f"PS_{profile_name}"  # nazwa pliku = label
            out = os.path.join(perms_dir, f"{ps_name}.permissionset-meta.xml")

            header = dict(header_base)
            header["label"] = ps_name  # <- KLUCZOWE: label = nazwa pliku bez rozszerzenia

            ps_tree = self._build_permission_set(extracted, target_ns=ns, header=header)
            self._write_pretty_xml(out, ps_tree)
            created_files.append(out)

        elif mode == "hybrid":
            for group_name, tag_local in self.SUPPORTED_TAGS.items():
                elems = extracted.get(tag_local, [])
                if not elems:
                    continue

                ps_name = f"PS_{profile_name}_{group_name}"  # nazwa pliku = label
                out = os.path.join(perms_dir, f"{ps_name}.permissionset-meta.xml")

                header = dict(header_base)
                header["label"] = ps_name  # <- KLUCZOWE: label = nazwa pliku bez rozszerzenia

                subset = {tag_local: elems}
                ps_tree = self._build_permission_set(subset, target_ns=ns, header=header)
                self._write_pretty_xml(out, ps_tree)
                created_files.append(out)
        else:
            raise ValueError("Nieznany tryb generowania (mirror/hybrid).")

        created_rel = [os.path.relpath(p, self.project_root) for p in created_files]
        return f"{profile_filename}: utworzono {len(created_files)} PS →\n- " + "\n- ".join(created_rel)

    # ===================== XML helpers & transforms =====================

    def _extract_profile_header(self, profile_root: ET.Element, fallback_label: str) -> dict:
        """
        Zwraca słownik z wartościami dla PermissionSet:
        - label: z <label> lub <fullName>, fallback: fallback_label (np. nazwa profilu z pliku)
        - license: z <userLicense> (jeśli jest)
        - hasActivationRequired: z <hasActivationRequired> (jeśli profil by miał); domyślnie 'false'
        """
        def find_text_any(local_names):
            for el in profile_root.iter():
                if self._local(el.tag) in local_names and el.text:
                    return el.text.strip()
            return ""

        label = fallback_label
        license_ = find_text_any({"userLicense"}) or ""
        has_act = find_text_any({"hasActivationRequired"}) or "false"

        return {
            "label": label,
            "license": license_,
            "hasActivationRequired": has_act,
        }

    def _extract_supported_blocks(self, profile_root: ET.Element) -> dict:
        """Zwraca dict local_tag -> [deepcopy(elementów)] wyciągniętych z profilu."""
        res = {v: [] for v in self.SUPPORTED_TAGS.values()}
        for child in list(profile_root):
            lname = self._local(child.tag)
            if lname in res:
                res[lname].append(deepcopy(child))
        return res

    def _remove_supported_blocks(self, profile_root: ET.Element) -> bool:
        """Usuwa ze źródłowego profilu wszystkie wspierane bloki. Zwraca True, jeśli cokolwiek usunięto."""
        removed = False
        for child in list(profile_root):
            if self._local(child.tag) in self.SUPPORTED_TAGS.values():
                profile_root.remove(child)
                removed = True
        return removed

    def _build_permission_set(self, extracted: dict, target_ns: str | None, header: dict) -> ET.ElementTree:
        """
        Tworzy PermissionSet i wkleja bloki z profilu.
        Dodatkowo ustawia:
        <hasActivationRequired>, <label>, <license>
        """
        ns = target_ns or self.METADATA_NS
        ET.register_namespace("", ns)

        def tag(name: str) -> str:
            return f"{{{ns}}}{name}"

        ps_root = ET.Element(tag("PermissionSet"))

        # --- NAGŁÓWEK Z PROFILU ---
        # hasActivationRequired (domyślnie 'false' jeśli brak w profilu)
        ET.SubElement(ps_root, tag("hasActivationRequired")).text = header.get("hasActivationRequired", "false")
        # label (priorytet: <label> lub <fullName> z profilu; fallback: nazwa profilu)
        ET.SubElement(ps_root, tag("label")).text = header.get("label") or ""
        # license (z <userLicense> profilu; jeśli brak — można pominąć lub zostawić puste)
        lic_val = header.get("license", "")
        if lic_val:
            ET.SubElement(ps_root, tag("license")).text = lic_val
        else:
            # jeżeli koniecznie chcesz zawsze mieć tag:
            # ET.SubElement(ps_root, tag("license")).text = ""
            pass

        # --- ZAWARTOŚĆ (sekcje przeniesione z profilu) ---
        order = ["classAccesses", "fieldPermissions", "objectPermissions", "userPermissions", "customPermissions", "tabVisibilities"]

        for local in order:
            items = extracted.get(local, [])
            if not items:
                continue
            if local == "tabVisibilities":
                # Jeśli przenosisz również zakładki, zamień na tabSettings (PS używa innego węzła)
                for tv in items:
                    ts = ET.SubElement(ps_root, tag("tabSettings"))
                    t_val = self._child_text_by_local(tv, "tab")
                    v_val = self._child_text_by_local(tv, "visibility")
                    ET.SubElement(ts, tag("tab")).text = t_val
                    ET.SubElement(ts, tag("visibility")).text = v_val
            else:
                for elem in items:
                    self._retag_tree(elem, ns)  # upewnij się, że dzieci mają odpowiedni ns
                    ps_root.append(elem)

        return ET.ElementTree(ps_root)
    
    # ============================ UTILS ============================

    def _list_profiles(self, profiles_dir: str):
        """Obsługuje zarówno *.profile-meta.xml (SFDX) jak i ewentualnie *.profile."""
        out = []
        for fn in os.listdir(profiles_dir):
            if fn.endswith(".profile-meta.xml") or fn.endswith(".profile"):
                if os.path.isfile(os.path.join(profiles_dir, fn)):
                    out.append(fn)
        return out

    @staticmethod
    def _profile_name_from_filename(filename: str) -> str:
        if filename.endswith(".profile-meta.xml"):
            return filename[:-len(".profile-meta.xml")]
        if filename.endswith(".profile"):
            return filename[:-len(".profile")]
        return os.path.splitext(filename)[0]

    @staticmethod
    def _local(tag: str) -> str:
        return tag.split('}', 1)[-1] if tag.startswith('{') else tag

    @staticmethod
    def _root_ns(root: ET.Element) -> str | None:
        if root.tag.startswith("{"):
            return root.tag.split("}")[0][1:]
        return None

    @staticmethod
    def _child_text_by_local(el: ET.Element, local_name: str) -> str:
        for ch in el:
            if (ch.tag.split('}', 1)[-1] if ch.tag.startswith('{') else ch.tag) == local_name:
                return (ch.text or "").strip()
        return ""

    def _retag_tree(self, el: ET.Element, ns: str):
        """Ustawia namespace dla elementu i całej jego pod-gałęzi na ns."""
        def make_tag(local): return f"{{{ns}}}{local}"
        el.tag = make_tag(self._local(el.tag))
        for ch in el:
            self._retag_tree(ch, ns)

    @staticmethod
    def _write_pretty_xml(file_path: str, tree: ET.ElementTree):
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

    
    # def _write_pretty_xml(file_path: str, tree: ET.ElementTree):
    #     root = tree.getroot()
    #     if root.tag.startswith("{"):
    #         ns = root.tag.split("}")[0][1:]
    #         try:
    #             ET.register_namespace("", ns)
    #         except Exception:
    #             pass
    #     try:
    #         ET.indent(tree, space="    ", level=0)
    #     except AttributeError:
    #         pass
    #     tree.write(file_path, encoding="utf-8", xml_declaration=True)
