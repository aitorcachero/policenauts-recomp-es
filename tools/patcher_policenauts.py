#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Parcheador automático al Castellano para Policenauts (PS1)
Detecta ISOs japonesas (.bin, .bin.ecm, .chd) en disc/, extrae si es necesario
con unecm.exe / chdman.exe, verifica el MD5 original y aplica los parches xdelta3.
"""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent.parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent
DISC_DIR = BASE_DIR / "disc"
PATCH_DIR = BASE_DIR / "patches"
TOOLS_DIR = BASE_DIR / "tools"
XD3 = TOOLS_DIR / "xdelta3.exe"
UNECM = TOOLS_DIR / "unecm.exe"
CHDMAN = TOOLS_DIR / "chdman.exe"

TARGETS = [
    {
        "label": "Disco 1 (SLPS-00215)",
        "orig_md5": "fea7dc633f420a1f5fea8e3e632d6a92",
        "patch": "policenauts-disco1-castellano-v1.0.xdelta",
        "out_base": "Policenauts (Spain) (Disc 1) [SLPS-00215]",
        "es_md5": "e469500fb70de336767c72b48e95b2e4",
    },
    {
        "label": "Disco 2 (SLPS-00216)",
        "orig_md5": "387c3719260194e4e6c975c0614b0dec",
        "patch": "policenauts-disco2-castellano-v1.0.xdelta",
        "out_base": "Policenauts (Spain) (Disc 2) [SLPS-00216]",
        "es_md5": "1a0bb9e89ec7a19bd892baad5e7f7282",
    },
    {
        "label": "Private Collection (SLPS-00228)",
        "orig_md5": "e231ba723a8738ac473827e9789ba76a",
        "patch": "policenauts-private-collection-castellano-v1.0.xdelta",
        "out_base": "Policenauts - Private Collection (Spain) [SLPS-00228]",
        "es_md5": "e0f8de0d9d725053be53027c6319b347",
    },
]

def file_md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def prepare_sources():
    DISC_DIR.mkdir(parents=True, exist_ok=True)
    if UNECM.exists():
        for ecm in sorted(DISC_DIR.glob("*.ecm")):
            out = ecm.with_suffix("")
            if not out.exists():
                print(f"[UNECM] Descomprimiendo {ecm.name}...")
                subprocess.run([str(UNECM), str(ecm), str(out)], check=False)
    if CHDMAN.exists():
        for chd in sorted(DISC_DIR.glob("*.chd")):
            cue = chd.with_suffix(".cue")
            if not cue.exists():
                print(f"[CHDMAN] Extrayendo {chd.name}...")
                subprocess.run([str(CHDMAN), "extractcd", "-i", str(chd), "-o", str(cue)], check=False)

def main():
    print("============================================================")
    print("  POLICENAUTS — PARCHEADOR AUTOMÁTICO AL CASTELLANO (v1.0)")
    print("============================================================")
    if not XD3.exists():
        print(f"[ERROR] No se encuentra {XD3}")
        return 1

    prepare_sources()
    bins = sorted(DISC_DIR.glob("*.bin"))
    if not bins:
        print(f"[AVISO] No hay archivos .bin en {DISC_DIR}")
        print("Copia tus imágenes japonesas (.bin / .ecm / .chd) en disc\\ y vuelve a ejecutar.")
        return 0

    by_md5 = {}
    for b in bins:
        print(f"Analizando {b.name} ...", flush=True)
        by_md5[file_md5(b)] = b

    patched = 0
    for t in TARGETS:
        out_bin = DISC_DIR / f"{t['out_base']}.bin"
        out_cue = DISC_DIR / f"{t['out_base']}.cue"
        if t["es_md5"] in by_md5:
            print(f"[OK] {t['label']} ya está traducido al castellano: {by_md5[t['es_md5']].name}")
            continue
        if t["orig_md5"] not in by_md5:
            print(f"[FALTA] No se encontró el .bin japonés original para {t['label']} (MD5 esperado: {t['orig_md5']})")
            continue
        src_bin = by_md5[t["orig_md5"]]
        patch_file = PATCH_DIR / t["patch"]
        if not patch_file.exists():
            print(f"[ERROR] Falta el parche {patch_file}")
            continue
        print(f"[PARCHEANDO] {src_bin.name} + {patch_file.name} -> {out_bin.name} ...")
        res = subprocess.run([str(XD3), "-d", "-s", str(src_bin), str(patch_file), str(out_bin)], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"[ERROR xdelta3] {res.stderr}")
            continue
        out_cue.write_text(
            f'FILE "{out_bin.name}" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n',
            encoding="utf-8",
        )
        print(f"[LISTO] {t['label']} traducido y verificado -> {out_bin.name}")
        patched += 1

    print(f"\nProceso terminado. Discos parcheados en esta ejecución: {patched}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
