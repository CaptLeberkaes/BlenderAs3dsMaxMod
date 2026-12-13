# Trägt diesen Ordner als Skript-Verzeichnis in Blender ein, aktiviert den
# Max-Modus und speichert die Einstellungen. Das Add-on wird nicht kopiert,
# Blender lädt es direkt aus diesem Ordner. Eingetragene Ordner mit einer
# anderen Kopie des Add-ons werden ausgetragen.
#
# Aufruf:  blender.exe --background --python install.py

import os
import sys

import addon_utils
import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
ADDONS = os.path.join(ROOT, "addons")
MODULE = "max_mode"


def same(a, b):
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b))


def has_addon(directory):
    return os.path.isdir(os.path.join(directory, "addons", MODULE))


def remove_old_copies(dirs):
    """Entfernt Skript-Verzeichnisse mit einer anderen Kopie des Add-ons.

    Python lädt max_mode nur einmal; eine alte Kopie würde diese verdecken.
    Die Dateien der alten Kopie bleiben liegen, nur der Eintrag geht.
    """
    for entry in [d for d in dirs if d.directory]:
        path = bpy.path.abspath(entry.directory)
        if not same(path, ROOT) and has_addon(path):
            print("Alte Kopie ausgetragen:", path)
            dirs.remove(entry)
            old = os.path.join(path, "addons")
            while any(same(p, old) for p in sys.path):
                sys.path.remove(next(p for p in sys.path if same(p, old)))

    # Beim Start dieses Laufs kann die alte Kopie schon geladen worden sein
    loaded = sys.modules.get(MODULE)
    if loaded and not same(os.path.dirname(loaded.__file__),
                           os.path.join(ADDONS, MODULE)):
        addon_utils.disable(MODULE)
        for name in [n for n in sys.modules if n == MODULE or n.startswith(MODULE + ".")]:
            del sys.modules[name]

    # Kopien im Benutzerordner von Blender nur melden, nicht löschen
    user = bpy.utils.user_resource("SCRIPTS", path="addons")
    for name in (MODULE, MODULE + ".py"):
        if os.path.exists(os.path.join(user, name)):
            print("WARNUNG: weitere Kopie, bitte von Hand löschen:",
                  os.path.join(user, name))


def main():
    prefs = bpy.context.preferences
    dirs = prefs.filepaths.script_directories
    remove_old_copies(dirs)
    if not any(d.directory and same(d.directory, ROOT) for d in dirs):
        entry = dirs.new()
        entry.name = "BlenderMax"
        entry.directory = ROOT
        print("Skript-Verzeichnis eingetragen:", ROOT)
    else:
        print("Skript-Verzeichnis war schon eingetragen:", ROOT)

    if ADDONS not in sys.path:
        sys.path.append(ADDONS)

    module = addon_utils.enable(MODULE, default_set=True, persistent=True)
    if module is None:
        print("FEHLER: Add-on ließ sich nicht aktivieren.")
        return 1

    errors = module.selfcheck()
    for line in errors:
        print("FEHLER:", line)
    if errors:
        print("%d Befehle oder Eigenschaften passen nicht zu Blender %s."
              % (len(errors), bpy.app.version_string))
        return 1

    bpy.ops.wm.save_userpref()
    print("Max-Modus aktiv in Blender %s: %d Tasten, %d Knöpfe geprüft."
          % (bpy.app.version_string, len(module.KEYS),
             sum(len(t) for t in module.BUTTON_TABLES.values())))
    return 0


sys.exit(main())
