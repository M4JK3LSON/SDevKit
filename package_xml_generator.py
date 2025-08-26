import os
import re
import xml.etree.ElementTree as ET

class PackageXmlGenerator:
    """
    Generator package.xml dla projektów w modelu SFDX.
    Użycie:
        gen = PackageXmlGenerator("/ścieżka/do/projektu", api_version="60.0")
        out = gen.generate()  # zapisze do <projekt>/manifest/package.xml
    """
    METADATA_NS = "http://soap.sforce.com/2006/04/metadata"

    def __init__(self, project_root: str, api_version: str = "60.0"):
        self.project_root = project_root
        self.api_version = api_version
        ET.register_namespace("", self.METADATA_NS)

    @classmethod
    def generate_to(cls, project_root: str, api_version: str = "60.0", output_path: str | None = None) -> str:
        """Wygoda: jednowierszowe generowanie bez tworzenia instancji."""
        return cls(project_root, api_version).generate(output_path)

    def generate(self, output_path: str | None = None) -> str:
        """Skanuje force-app/main/default i zapisuje package.xml. Zwraca ścieżkę pliku."""
        default_path = os.path.join(self.project_root, "force-app", "main", "default")
        if not os.path.isdir(default_path):
            raise FileNotFoundError(f"Nie znaleziono katalogu: {default_path}")

        types_map = self._scan_all_metadata_types(default_path)

        if output_path is None:
            manifest_dir = os.path.join(self.project_root, "manifest")
            os.makedirs(manifest_dir, exist_ok=True)
            output_path = os.path.join(manifest_dir, "package.xml")

        self._write_package_xml(output_path, types_map, api_version=self.api_version)
        return output_path

    # --------------------------- SCAN ---------------------------

    def _scan_all_metadata_types(self, default_path: str) -> dict:
        from collections import defaultdict
        types = defaultdict(set)

        def add_from_files(folder, ext, mtype, strip_suffix=True):
            path = os.path.join(default_path, folder)
            if not os.path.isdir(path):
                return
            for fn in os.listdir(path):
                full = os.path.join(path, fn)
                if not os.path.isfile(full):
                    continue

                # Source file (np. .cls, .page, .resource)
                if fn.endswith(ext):
                    name = fn[: -len(ext)]
                    types[mtype].add(name)
                    continue

                # Meta files (np. .cls-meta.xml)
                meta_suffix = ext + "-meta.xml"
                if strip_suffix and fn.endswith(meta_suffix):
                    base = fn[: -len(meta_suffix)]
                    if base.endswith(ext):
                        base = base[: -len(ext)]
                    types[mtype].add(base)

        # Apex / VF / Tabs / Integracje
        add_from_files("classes", ".cls", "ApexClass")
        add_from_files("triggers", ".trigger", "ApexTrigger")
        add_from_files("pages", ".page", "ApexPage")
        add_from_files("components", ".component", "ApexComponent")
        add_from_files("tabs", ".tab", "CustomTab")
        add_from_files("namedCredentials", ".namedCredential", "NamedCredential")
        add_from_files("remoteSiteSettings", ".remoteSite", "RemoteSiteSetting")

        # Profile / Permission Sety / Grupy
        add_from_files("profiles", ".profile", "Profile")
        add_from_files("permissionsets", ".permissionset", "PermissionSet")
        add_from_files("permissionsetgroups", ".permissionsetgroup", "PermissionSetGroup")

        # Flows
        add_from_files("flows", ".flow", "Flow")
        add_from_files("flowDefinitions", ".flowDefinition", "FlowDefinition")

        # Aplikacje
        add_from_files("applications", ".app", "CustomApplication")

        # Static Resources
        add_from_files("staticresources", ".resource", "StaticResource")

        # Lightning bundles
        self._add_bundles(default_path, "lwc", "LightningComponentBundle", types)
        self._add_bundles(default_path, "aura", "AuraDefinitionBundle", types)
        self._add_bundles(default_path, "experiences", "ExperienceBundle", types)

        # Custom Labels (zwykle jeden plik -> używamy wildcards)
        if os.path.isdir(os.path.join(default_path, "labels")):
            types["CustomLabel"].add("*")

        # Settings
        settings_dir = os.path.join(default_path, "settings")
        if os.path.isdir(settings_dir):
            for fn in os.listdir(settings_dir):
                if fn.endswith(".settings-meta.xml"):
                    member = fn.replace(".settings-meta.xml", "")
                    types["Settings"].add(member)

        # Custom Metadata (rekordy)
        cmd_dir = os.path.join(default_path, "customMetadata")
        if os.path.isdir(cmd_dir):
            for fn in os.listdir(cmd_dir):
                if fn.endswith(".md-meta.xml"):
                    member = fn.replace(".md-meta.xml", "")
                    types["CustomMetadata"].add(member)

        # Obiekty i subkomponenty
        objects_dir = os.path.join(default_path, "objects")
        if os.path.isdir(objects_dir):
            for obj_name in os.listdir(objects_dir):
                obj_path = os.path.join(objects_dir, obj_name)
                if not os.path.isdir(obj_path):
                    continue

                # CustomObject
                if os.path.isfile(os.path.join(obj_path, f"{obj_name}.object-meta.xml")):
                    types["CustomObject"].add(obj_name)

                # Subkomponenty: Object.SubName
                def add_sub(subfolder, mtype, suffix):
                    sf = os.path.join(obj_path, subfolder)
                    if not os.path.isdir(sf):
                        return
                    for fn in os.listdir(sf):
                        if fn.endswith(suffix):
                            base = fn[: -len(suffix)]
                            types[mtype].add(f"{obj_name}.{base}")

                add_sub("fields",           "CustomField",     ".field-meta.xml")
                add_sub("recordTypes",      "RecordType",      ".recordType-meta.xml")
                add_sub("listViews",        "ListView",        ".listView-meta.xml")
                add_sub("webLinks",         "WebLink",         ".webLink-meta.xml")
                add_sub("fieldSets",        "FieldSet",        ".fieldSet-meta.xml")
                add_sub("validationRules",  "ValidationRule",  ".validationRule-meta.xml")
                add_sub("compactLayouts",   "CompactLayout",   ".compactLayout-meta.xml")
                add_sub("sharingReasons",   "SharingReason",   ".sharingReason-meta.xml")
                add_sub("businessProcesses","BusinessProcess", ".businessProcess-meta.xml")

        # Layouts
        layouts_dir = os.path.join(default_path, "layouts")
        if os.path.isdir(layouts_dir):
            for fn in os.listdir(layouts_dir):
                if fn.endswith(".layout-meta.xml"):
                    base = fn.replace(".layout-meta.xml", "")
                    types["Layout"].add(base)

        # Folderowane (Report, Dashboard, Document, EmailTemplate)
        self._scan_foldered(default_path, "reports", ".report-meta.xml", "Report", "ReportFolder", types)
        self._scan_foldered(default_path, "dashboards", ".dashboard-meta.xml", "Dashboard", "DashboardFolder", types)
        self._scan_foldered(default_path, "documents", ".document-meta.xml", "Document", "DocumentFolder", types)
        self._scan_foldered(default_path, "email", ".email-meta.xml", "EmailTemplate", "EmailFolder", types)

        return types

    def _add_bundles(self, default_path: str, folder: str, mtype: str, types: dict) -> None:
        bpath = os.path.join(default_path, folder)
        if not os.path.isdir(bpath):
            return
        for name in os.listdir(bpath):
            full = os.path.join(bpath, name)
            if os.path.isdir(full):
                types[mtype].add(name)

    def _scan_foldered(self, default_path: str, folder: str, suffix: str, item_type: str, folder_type: str, types: dict) -> None:
        """
        Skanuje typy folderowane: członkowie jako Folder/Item, a nazwy folderów trafiają do *Folder.
        """
        base = os.path.join(default_path, folder)
        if not os.path.isdir(base):
            return

        for root_dir, dirs, files in os.walk(base):
            rel = os.path.relpath(root_dir, base)
            folder_name = "unfiled$public" if rel == "." else rel.replace("\\", "/")
            if rel != ".":
                top_folder = rel.split(os.sep, 1)[0]
                types[folder_type].add(top_folder)
            for fn in files:
                if fn.endswith(suffix):
                    item = fn[: -len(suffix)]
                    types[item_type].add(f"{folder_name}/{item}")

    # --------------------------- WRITE ---------------------------

    def _write_package_xml(self, out_path: str, types_map: dict, api_version: str = "60.0") -> None:
        ns = self.METADATA_NS
        pkg = ET.Element(f"{{{ns}}}Package")

        for tname in sorted(types_map.keys(), key=lambda s: s.lower()):
            members = sorted(types_map[tname], key=lambda s: s.lower())
            if not members:
                continue
            t = ET.SubElement(pkg, f"{{{ns}}}types")
            for m in members:
                ET.SubElement(t, f"{{{ns}}}members").text = m
            ET.SubElement(t, f"{{{ns}}}name").text = tname

        ET.SubElement(pkg, f"{{{ns}}}version").text = api_version

        tree = ET.ElementTree(pkg)
        self._write_pretty_xml(out_path, tree)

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

    # @staticmethod
    # def _write_pretty_xml(file_path: str, tree: ET.ElementTree) -> None:
    #     try:
    #         ET.indent(tree, space="  ", level=0)  # Python 3.9+
    #     except AttributeError:
    #         pass
    #     tree.write(file_path, encoding="utf-8", xml_declaration=True)