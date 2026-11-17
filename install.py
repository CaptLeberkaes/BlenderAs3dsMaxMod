# Trägt diesen Ordner als Skript-Verzeichnis in Blender ein, aktiviert den
# Max-Modus und speichert die Einstellungen. Das Add-on wird nicht kopiert,
# Blender lädt es direkt aus diesem Ordner.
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


def main():
    prefs = bpy.context.preferences
    dirs = prefs.filepaths.script_directories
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
