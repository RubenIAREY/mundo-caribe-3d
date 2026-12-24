#!/bin/bash
# haz.sh <zona> [muestras]: rehace la zona y su luz
cd "$(dirname "$0")"; blender -b --factory-startup -P blender/$1.py 2>&1 | grep -i "error\|GLB \|Trace\|line \|interiores" | cut -c1-240
blender -b --factory-startup -P blender/$([ -f blender/luz_$1.py ] && echo luz_$1 || echo luz).py -- $1 ${2:-128} 2>&1 | grep -i "error\|Trace\|line \|puntos\|dentro de\|LUZ \|sin pieza" | grep -v Deprec | cut -c1-300
