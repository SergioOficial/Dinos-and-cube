"""Lectura y escritura del formato de mundo .world de Dinos and Cubes.

El formato es JSON UTF-8 con extensión .world para facilitar su identificación.
"""
import json

FORMAT = "dinos-and-cubes-world"
FORMAT_VERSION = 1

def write_world(path, data):
    if data.get("format") != FORMAT or data.get("format_version") != FORMAT_VERSION:
        raise ValueError("Formato de mundo no compatible")
    with open(path, "w", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)

def read_world(path):
    with open(path, "r", encoding="utf-8") as stream:
        data = json.load(stream)
    if data.get("format") != FORMAT or data.get("format_version") != FORMAT_VERSION:
        raise ValueError("El archivo no es un mundo compatible de Dinos and Cubes")
    return data
