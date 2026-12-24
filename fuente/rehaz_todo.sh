#!/bin/bash
# rehaz_todo.sh : rehace el mundo entero desde cero (unas dos horas). Hace falta Blender 5.3, Python 3 (numpy, pillow, shapely) y Node.
cd "$(dirname "$0")"; set -e; B="blender -b --factory-startup -P"
py -X utf8 blender/texturas.py; py -X utf8 blender/cielos.py; py -X utf8 blender/ramos.py
for p in plantas muebles vehiculos animales personaje; do $B blender/$p.py; done
py -X utf8 blender/plano.py
for z in hotel joya chichen cenote valladolid xelha; do bash haz.sh $z; done
cd web; [ -d node_modules ] || npm ci; node monta.mjs
