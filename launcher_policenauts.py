#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Policenauts Recompiled — Master Launcher (Edición Castellano)
Soporta Disco 1 (SLPS-00215), Disco 2 (SLPS-00216) y Private Collection (SLPS-00228),
con parcheador automático xdelta3 integrado y todas las mejoras gráficas/audio.
"""

import os
import sys
import subprocess
from pathlib import Path
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from PIL import Image

C_BG_DEEP       = "#0a0f1d"
C_CARD_BG       = "#101828"
C_CARD_HOVER    = "#16233b"
C_BORDER        = "#1e293b"
C_BORDER_ACTIVE = "#334155"
C_ORANGE        = "#ff7600"
C_ORANGE_HOVER  = "#ff8c26"
C_TEXT_WHITE    = "#f8fafc"
C_TEXT_MUTED    = "#94a3b8"
C_CYAN          = "#38bdf8"
C_GREEN         = "#22c55e"
C_GOLD          = "#fbbf24"

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

def find_game_environment():
    candidates = [
        (BASE_DIR / "policenauts-recomp" / "build-release" / "Policenauts_Recompiled__Castellano_.exe", BASE_DIR / "policenauts-recomp" / "build-release"),
        (BASE_DIR / "build-release" / "Policenauts_Recompiled__Castellano_.exe", BASE_DIR / "build-release"),
        (BASE_DIR / "Policenauts_Recompiled.exe", BASE_DIR),
        (BASE_DIR / "Policenauts.exe", BASE_DIR),
    ]
    for exe, work_dir in candidates:
        if exe.exists() and (work_dir / "disc").exists():
            return exe.resolve(), work_dir.resolve()
    for exe, work_dir in candidates:
        if exe.exists():
            return exe.resolve(), work_dir.resolve()
    return (BASE_DIR / "Policenauts_Recompiled.exe").resolve(), BASE_DIR.resolve()

GAME_EXE, GAME_WORK_DIR = find_game_environment()

def find_private_collection_exe():
    candidates = [
        GAME_WORK_DIR / "Policenauts_Private_Collection.exe",
        BASE_DIR / "Policenauts_Private_Collection.exe",
        BASE_DIR / "policenauts-recomp" / "private_collection" / "build-release" / "psx-runtime.exe",
        BASE_DIR / "private_collection" / "build-release" / "psx-runtime.exe",
    ]
    for p in candidates:
        if p.exists():
            return p.resolve()
    return GAME_WORK_DIR / "Policenauts_Private_Collection.exe"

PC_EXE = find_private_collection_exe()

DISCS_INFO = [
    {
        "id": 1,
        "title": "DISCO 1: Beyond Coast — Acto 1 (SLPS-00215)",
        "cue": "disc/Policenauts (Spain) (Disc 1) [SLPS-00215].cue",
        "tokens": ("disc 1", "disc1", "disco 1", "00215"),
        "desc": "Investigación inicial en Old L.A. y llegada a la colonia espacial Beyond Coast."
    },
    {
        "id": 2,
        "title": "DISCO 2: Beyond Coast — Acto 2 (SLPS-00216)",
        "cue": "disc/Policenauts (Spain) (Disc 2) [SLPS-00216].cue",
        "tokens": ("disc 2", "disc2", "disco 2", "00216"),
        "desc": "Segunda mitad de la aventura y desenlace en la colonia orbital."
    },
    {
        "id": 3,
        "title": "PRIVATE COLLECTION: Disco Extra / Galería (SLPS-00228)",
        "cue": "disc/Policenauts - Private Collection (Spain) [SLPS-00228].cue",
        "tokens": ("private", "00228"),
        "desc": "Material exclusivo de desarrollo, diseños, voces, demos y extras traducidos."
    },
]

def parse_toml(path: Path) -> dict:
    data = {}
    if not path.exists():
        return data
    section = ""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="ignore")
    except Exception:
        return data
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            data.setdefault(section, {})
        elif "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.split("#", 1)[0].strip()
            if v.startswith('"') and v.endswith('"') and len(v) >= 2:
                v = v[1:-1]
            if section:
                data.setdefault(section, {})[k] = v
            else:
                data[k] = v
    return data

def save_mod_state(work_dirs: list, hd_textures_enabled: bool, dump_enabled: bool, shader_val: str = "", tex_filt: str = "xbr", sharp_mode: str = "smooth"):
    for wdir in work_dirs:
        try:
            mods_dir = wdir / "mods"
            mods_dir.mkdir(parents=True, exist_ok=True)
            for serial in ("SLPS-00215", "SLPS-00216", "SLPS-00228"):
                tp = mods_dir / "texture-packs" / serial
                (tp / "replacements").mkdir(parents=True, exist_ok=True)
                (tp / "dumps").mkdir(parents=True, exist_ok=True)
                cfg = tp / "config.yaml"
                if not cfg.exists():
                    cfg.write_text(
                        f"# DuckStation / PSXRecomp Texture Replacement Configuration ({serial})\n"
                        "ReducePaletteRange: true\nConvertCopiesToWrites: false\n"
                        "ReplacementScaleLinearFilter: false\nMaxReplacementCacheVRAMUsage: 2048\n"
                        "MaxHashCacheVRAMUsageMB: 2048\n",
                        encoding="utf-8"
                    )
            if "crt" in str(shader_val).lower():
                sharp_mode = "smooth"
                tex_filt = "bilinear"
            state_path = mods_dir / "state.toml"
            toml_text = f"""format_version = 2

[[package]]
id = "psx.enhancement.hd-textures"
version = "1.0.0"

[[package]]
id = "psx.enhancement.image-filtering"
version = "1.0.0"

[[feature]]
package_id = "psx.enhancement.hd-textures"
id = "hd-textures"
enabled = {"true" if hd_textures_enabled else "false"}
[feature.values]
dump = "{"true" if dump_enabled else "false"}"
replacements = "{"true" if hd_textures_enabled else "false"}"
[feature.resources]
pack = "mods/texture-packs/SLPS-00215"

[[feature]]
package_id = "psx.enhancement.image-filtering"
id = "image-filtering"
enabled = true
[feature.values]
smoothing = "{sharp_mode}"
texture_filtering = "{tex_filt}"
fmv_filtering = "bicubic"
"""
            state_path.write_text(toml_text, encoding="utf-8")
        except Exception:
            pass

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class PolicenautsModernLauncher(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Policenauts Recompiled — Master Launcher (Edición Castellano)")
        self.configure(fg_color=C_BG_DEEP)

        for ic in (BASE_DIR / "assets" / "img" / "icon.ico", GAME_WORK_DIR / "assets" / "img" / "icon.ico"):
            if ic.exists():
                try:
                    self.iconbitmap(str(ic))
                    break
                except Exception:
                    pass

        self.is_fullscreen = True
        self.geometry("1280x760")
        self.minsize(1024, 680)
        self.after(50, lambda: self.attributes("-fullscreen", True))
        self.bind("<F11>", self.toggle_fullscreen)
        self.bind("<Alt-Return>", self.toggle_fullscreen)
        self.bind("<Return>", lambda e: self.launch_game())
        self.bind("<Escape>", lambda e: self.destroy())

        self.selected_disc = tk.IntVar(value=1)
        self.game_fullscreen = tk.IntVar(value=1)
        self.aspect_ratio = tk.StringVar(value="4:3")
        self.resolution = tk.StringVar(value="native")
        self.supersample = tk.StringVar(value="1.0")
        self.pgxp_enabled = tk.BooleanVar(value=False)
        self.pgxp_depth = tk.BooleanVar(value=False)
        self.perspective_enabled = tk.BooleanVar(value=False)
        self.post_shader = tk.StringVar(value="shaders/hd_smooth_sharp.pfx")
        self.text_upscale = tk.StringVar(value="nearest")
        self.window_smoothing = tk.StringVar(value="smooth")
        self.vsync_enabled = tk.StringVar(value="on")
        self.spu_hq_enabled = tk.BooleanVar(value=True)
        self.analog_mode = tk.StringVar(value="digital")
        self.hd_textures_enabled = tk.BooleanVar(value=True)
        self.texture_dump_enabled = tk.BooleanVar(value=False)
        self.active_preset_name = tk.StringVar(value="🌟 HD Suave + Nítido (4:3)")

        self.load_existing_toml()
        self.build_ui()

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.attributes("-fullscreen", self.is_fullscreen)
        if hasattr(self, "btn_fs_toggle"):
            txt = "🗖 Salir de Pantalla Completa (F11)" if self.is_fullscreen else "⛶ Pantalla Completa (F11)"
            self.btn_fs_toggle.configure(text=txt)

    def load_existing_toml(self):
        for fname in ("game.toml", "settings.toml"):
            toml_path = GAME_WORK_DIR / fname
            if not toml_path.exists():
                continue
            data = parse_toml(toml_path)
            if "video" in data:
                v = data["video"]
                if "fullscreen" in v:
                    try:
                        self.game_fullscreen.set(int(v["fullscreen"]))
                    except ValueError:
                        self.game_fullscreen.set(1 if v["fullscreen"].lower() == "true" else 0)
                if "aspect_ratio" in v: self.aspect_ratio.set(v["aspect_ratio"])
                if "internal_resolution" in v: self.resolution.set(v["internal_resolution"])
                if "supersample" in v: self.supersample.set(v["supersample"])
                if "pgxp_depth_buffer" in v: self.pgxp_depth.set(v["pgxp_depth_buffer"].lower() == "true")
                if "geometry_correction" in v: self.pgxp_enabled.set(v["geometry_correction"].lower() == "true")
                if "perspective_texturing" in v: self.perspective_enabled.set(v["perspective_texturing"].lower() == "true")
                if "post_shader" in v:
                    ps = v["post_shader"]
                    self.post_shader.set("none" if ps == "" else ps)
                if "texture_filtering" in v and v["texture_filtering"] in ("xbr", "nearest", "bilinear"):
                    self.text_upscale.set(v["texture_filtering"])
                if "vsync" in v: self.vsync_enabled.set(v["vsync"])
            if "audio" in data:
                a = data["audio"]
                if "spu_hq" in a: self.spu_hq_enabled.set(a["spu_hq"].lower() == "true")
            if "controller" in data:
                c = data["controller"]
                if "default_mode" in c: self.analog_mode.set(c["default_mode"])

    def build_ui(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)
        self.grid_columnconfigure(0, weight=0, minsize=400)
        self.grid_columnconfigure(1, weight=1)

        # Panel Izquierdo
        left_panel = ctk.CTkFrame(self, fg_color=C_CARD_BG, corner_radius=12, border_width=1, border_color=C_BORDER)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(16, 8), pady=(16, 8))

        poster_path = next((p for p in (BASE_DIR / "assets" / "img" / "poster.png", GAME_WORK_DIR / "assets" / "img" / "poster.png") if p.exists()), None)
        if poster_path:
            try:
                pil_img = Image.open(poster_path)
                ratio = 370 / pil_img.width
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(370, min(int(pil_img.height * ratio), 220)))
                ctk.CTkLabel(left_panel, image=ctk_img, text="").pack(padx=14, pady=(14, 8))
            except Exception:
                pass

        ctk.CTkLabel(left_panel, text="POLICENAUTS", font=ctk.CTkFont(size=22, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(padx=16, pady=(2, 0))
        ctk.CTkLabel(left_panel, text="EDICIÓN CASTELLANO — RECOMPILED v1.0", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_ORANGE).pack(padx=16, pady=(0, 6))

        tags_box = ctk.CTkFrame(left_panel, fg_color=C_BG_DEEP, corner_radius=8, border_width=1, border_color=C_BORDER)
        tags_box.pack(fill="x", padx=14, pady=4)
        for t in [
            "✔ Traducción al Castellano (Parches xdelta3 v1.0)",
            "✔ Discos: D1 (SLPS-00215) + D2 (SLPS-00216) + Private",
            "✔ Gráficos: 4K UHD SSAA 2.0x + Filtro FMV Bicúbico",
            "✔ Audio: SPU HQ 48 kHz + 60 FPS NTSC Nativos",
            "✔ Parcheador Automático + Soporte Texturas HD",
        ]:
            ctk.CTkLabel(tags_box, text=t, font=ctk.CTkFont(size=11), text_color=C_CYAN, anchor="w").pack(fill="x", padx=10, pady=2)

        chk_box = ctk.CTkFrame(left_panel, fg_color=C_BG_DEEP, corner_radius=8, border_width=1, border_color=C_BORDER)
        chk_box.pack(fill="x", padx=14, pady=(6, 4))
        ctk.CTkLabel(chk_box, text="MD5 ISOs JAPONESAS ORIGINALES:", font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=C_GOLD, anchor="w").pack(fill="x", padx=10, pady=(5, 1))
        for line in [
            "D1 (SLPS-00215): fea7dc633f420a1f5fea8e3e632d6a92",
            "D2 (SLPS-00216): 387c3719260194e4e6c975c0614b0dec",
            "PC (SLPS-00228): e231ba723a8738ac473827e9789ba76a",
        ]:
            ctk.CTkLabel(chk_box, text=line, font=ctk.CTkFont(family="Consolas", size=9), text_color=C_TEXT_MUTED, anchor="w").pack(fill="x", padx=10, pady=1)

        self.btn_fs_toggle = ctk.CTkButton(
            left_panel, text="🗖 Salir de Pantalla Completa (F11)",
            font=ctk.CTkFont(size=11, weight="bold"), fg_color=C_CARD_HOVER, hover_color=C_BORDER_ACTIVE,
            border_width=1, border_color=C_BORDER, command=self.toggle_fullscreen
        )
        self.btn_fs_toggle.pack(side="bottom", fill="x", padx=14, pady=12)

        # Panel Derecho
        right_panel = ctk.CTkFrame(self, fg_color=C_CARD_BG, corner_radius=12, border_width=1, border_color=C_BORDER)
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(8, 16), pady=(16, 8))

        self.tabview = ctk.CTkTabview(right_panel, fg_color=C_CARD_BG, segmented_button_fg_color=C_BG_DEEP,
                                      segmented_button_selected_color=C_ORANGE,
                                      segmented_button_selected_hover_color=C_ORANGE_HOVER,
                                      segmented_button_unselected_color=C_BG_DEEP, text_color=C_TEXT_WHITE)
        self.tabview.pack(fill="both", expand=True, padx=14, pady=10)

        self.build_play_tab(self.tabview.add("🎮 DISCOS Y PRESETS"))
        self.build_video_tab(self.tabview.add("🖥️ VÍDEO Y PGXP"))
        self.build_textures_tab(self.tabview.add("🖼️ TEXTURAS HD & PARCHES"))
        self.build_controls_tab(self.tabview.add("🕹️ CONTROLES Y AUDIO"))

        # Footer
        footer = ctk.CTkFrame(self, fg_color=C_CARD_BG, corner_radius=12, border_width=1, border_color=C_BORDER, height=76)
        footer.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=(4, 16))
        footer.grid_columnconfigure(0, weight=1)

        self.disc_status_lbl = ctk.CTkLabel(footer, text="", font=ctk.CTkFont(size=12, weight="bold"), anchor="w")
        self.disc_status_lbl.grid(row=0, column=0, padx=20, pady=16, sticky="w")
        self.refresh_disc_status()

        ctk.CTkButton(footer, text="✕ Salir (Esc)", font=ctk.CTkFont(size=13, weight="bold"),
                      fg_color=C_BG_DEEP, hover_color="#3f1d1d", border_width=1, border_color=C_BORDER,
                      width=130, height=44, command=self.destroy).grid(row=0, column=1, padx=(0, 10), pady=14)

        self.btn_launch = ctk.CTkButton(footer, text="▶ INICIAR POLICENAUTS (ENTER)",
                                        font=ctk.CTkFont(size=15, weight="bold"),
                                        fg_color=C_ORANGE, hover_color=C_ORANGE_HOVER, text_color="#000000",
                                        width=320, height=46, command=self.launch_game)
        self.btn_launch.grid(row=0, column=2, padx=(0, 16), pady=14)

    def resolve_disc_cue(self, disc_id: int) -> str:
        info = next((d for d in DISCS_INFO if d["id"] == disc_id), DISCS_INFO[0])
        default_cue = info["cue"]
        if (GAME_WORK_DIR / default_cue).exists():
            return default_cue
        disc_dir = GAME_WORK_DIR / "disc"
        if disc_dir.exists():
            for c in sorted(disc_dir.glob("*.cue")):
                low = c.name.lower()
                if any(t in low for t in info["tokens"]):
                    return f"disc/{c.name}"
        return default_cue

    def refresh_disc_status(self):
        cue = self.resolve_disc_cue(self.selected_disc.get())
        if (GAME_WORK_DIR / cue).exists():
            self.disc_status_lbl.configure(text=f"✔ Disco listo: {cue}", text_color=C_GREEN)
        else:
            self.disc_status_lbl.configure(text="⚠ Falta disco traducido en disc\\ (usa 'Aplicar Parches Castellano')", text_color=C_GOLD)

    def build_play_tab(self, tab):
        disc_frame = ctk.CTkFrame(tab, fg_color=C_BG_DEEP, corner_radius=8, border_width=1, border_color=C_BORDER)
        disc_frame.pack(fill="x", padx=16, pady=(6, 6))
        ctk.CTkLabel(disc_frame, text="SELECCIONAR DISCO A INICIAR:", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C_CYAN).pack(anchor="w", padx=14, pady=(8, 4))

        for d in DISCS_INFO:
            rb = ctk.CTkRadioButton(disc_frame, text=f"{d['title']}  —  {d['desc']}",
                                    variable=self.selected_disc, value=d["id"],
                                    font=ctk.CTkFont(size=11, weight="bold"),
                                    fg_color=C_ORANGE, hover_color=C_ORANGE_HOVER, text_color=C_TEXT_WHITE,
                                    command=self.refresh_disc_status)
            rb.pack(anchor="w", padx=16, pady=3)

        fs_frame = ctk.CTkFrame(tab, fg_color=C_BG_DEEP, corner_radius=8, border_width=1, border_color=C_BORDER)
        fs_frame.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(fs_frame, text="MODO DE PANTALLA:", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_CYAN).pack(side="left", padx=14, pady=8)
        for val, lbl in ((1, "⛶ Sin Bordes"), (2, "🖥️ Exclusiva"), (0, "🪟 Ventana")):
            ctk.CTkRadioButton(fs_frame, text=lbl, variable=self.game_fullscreen, value=val,
                               font=ctk.CTkFont(size=11, weight="bold"), fg_color=C_ORANGE,
                               hover_color=C_ORANGE_HOVER, text_color=C_TEXT_WHITE).pack(side="left", padx=10, pady=8)

        preset_frame = ctk.CTkFrame(tab, fg_color="transparent")
        preset_frame.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(preset_frame, text="PRESETS EN UN CLIC:", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=C_ORANGE).pack(anchor="w", pady=(0, 4))

        presets_box = ctk.CTkFrame(preset_frame, fg_color="transparent")
        presets_box.pack(fill="x")
        presets_box.grid_columnconfigure((0, 1, 2, 3, 4), weight=1)

        presets = [
            ("🌟 HD Suave + Nítido", "De-Blur + AMD CAS (1 Pasada)\n4:3 Proporción Original\nSuave sin Perder Definición\nIdeal 1080p y 4K",
             lambda: self.apply_preset("4:3", "native", "1.0", False, False, False, "shaders/hd_smooth_sharp.pfx", "on", 1, "🌟 HD Suave + Nítido (4:3)", "nearest", "smooth")),
            ("📐 HD Suave 16:9", "De-Blur + AMD CAS (1 Pasada)\n16:9 Pantalla Completa\nTextos Limpios en 1080p/4K\nSin Franjas Laterales",
             lambda: self.apply_preset("16:9", "native", "1.0", False, False, False, "shaders/hd_smooth_sharp.pfx", "on", 1, "📐 HD Suave + Nítido 16:9", "nearest", "smooth")),
            ("📺 CRT Retro 1996", "1440x1080 (4:3)\nScanlines CRT Trinitron\nAudio SPU HQ 48 kHz\nExperiencia Original",
             lambda: self.apply_preset("4:3", "1080p", "1.0", False, False, False, "shaders/crt_scanlines.pfx", "on", 1, "📺 CRT Retro 1996", "bilinear", "smooth")),
            ("⚡ 4K + CAS Shader", "3840x2160 SSAA 2.0x\n4:3 Filtro xBR + CAS\nAlta Definición Clásica\nPara GPUs Potentes",
             lambda: self.apply_preset("4:3", "4k", "2.0", False, False, False, "shaders/remaster_cinematic.pfx", "on", 1, "⚡ 4K + CAS Shader", "xbr", "smooth")),
            ("🛡️ Modo Compatible", "1280x720 Ventana\nSin Shader / Sin Depth\nOpenGL Básico Ligero\nIdeal PCs Antiguos",
             lambda: self.apply_preset("4:3", "720p", "1.0", False, False, False, "none", "on", 0, "🛡️ Modo Compatible (PC Antiguo)", "nearest", "smooth")),
        ]

        for idx, (p_title, p_desc, p_cmd) in enumerate(presets):
            ctk.CTkButton(presets_box, text=f"{p_title}\n\n{p_desc}", font=ctk.CTkFont(size=11, weight="bold"),
                          fg_color=C_BG_DEEP, hover_color=C_CARD_HOVER, border_width=1, border_color=C_BORDER,
                          text_color=C_TEXT_WHITE, command=p_cmd, height=100).grid(row=0, column=idx, sticky="nsew", padx=3, pady=4)

        self.preset_status_lbl = ctk.CTkLabel(tab, text=f"✔ Preset Activo: {self.active_preset_name.get()}",
                                              font=ctk.CTkFont(size=12, weight="bold"), text_color=C_GREEN)
        self.preset_status_lbl.pack(anchor="w", padx=20, pady=(6, 2))

    def apply_preset(self, aspect, res, ss, pgxp, depth, persp, shader, vsync, fs, name, tex_filt="xbr", smoothing="smooth"):
        self.aspect_ratio.set(aspect)
        self.resolution.set(res)
        self.supersample.set(ss)
        self.pgxp_enabled.set(pgxp)
        self.pgxp_depth.set(depth)
        self.perspective_enabled.set(persp)
        self.post_shader.set(shader)
        self.vsync_enabled.set(vsync)
        self.game_fullscreen.set(fs)
        self.text_upscale.set(tex_filt)
        self.window_smoothing.set(smoothing)
        self.active_preset_name.set(name)
        self.preset_status_lbl.configure(text=f"✔ Preset Activo: {name} (Aplicado)")

    def build_video_tab(self, tab):
        frame = ctk.CTkFrame(tab, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=16, pady=10)

        fs_labels = {1: "Pantalla Completa Sin Bordes", 2: "Pantalla Completa Exclusiva", 0: "Modo Ventana"}
        fs_values = {v: k for k, v in fs_labels.items()}
        self.fs_menu_var = tk.StringVar(value=fs_labels.get(self.game_fullscreen.get(), "Pantalla Completa Sin Bordes"))
        self.game_fullscreen.trace_add("write", lambda *_: self.fs_menu_var.set(fs_labels.get(self.game_fullscreen.get(), "Pantalla Completa Sin Bordes")))

        fs_row = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        fs_row.pack(fill="x", pady=4)
        ctk.CTkLabel(fs_row, text="Modo de Pantalla (Ventana / Pantalla Completa):", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=9)
        ctk.CTkOptionMenu(fs_row, values=list(fs_labels.values()), variable=self.fs_menu_var,
                          command=lambda c: self.game_fullscreen.set(fs_values.get(c, 1)),
                          fg_color=C_CARD_BG, button_color=C_ORANGE, button_hover_color=C_ORANGE_HOVER, width=220).pack(side="right", padx=14)

        def add_opt(lbl, var, vals):
            r = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
            r.pack(fill="x", pady=4)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(size=12, weight="bold"), text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=9)
            ctk.CTkOptionMenu(r, values=vals, variable=var, fg_color=C_CARD_BG, button_color=C_ORANGE,
                              button_hover_color=C_ORANGE_HOVER, width=180).pack(side="right", padx=14)

        def add_sw(lbl, var):
            r = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
            r.pack(fill="x", pady=4)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(size=12, weight="bold"), text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=9)
            ctk.CTkSwitch(r, text="", variable=var, progress_color=C_ORANGE).pack(side="right", padx=14)

        add_opt("Relación de Aspecto (4:3 Sin Estirar / 16:9 Lleno):", self.aspect_ratio, ["4:3", "16:9", "21:9"])
        add_opt("Resolución Interna de Renderizado:", self.resolution, ["native", "4k", "1440p", "1080p", "720p"])
        add_opt("Escalado de Textos y Arte 2D (xBR Recomendado):", self.text_upscale, ["xbr", "nearest", "bilinear"])
        add_opt("Escalado Final de Ventana (Smooth / Sharp):", self.window_smoothing, ["smooth", "sharp"])
        add_opt("Supersampling (SSAA Antialiasing):", self.supersample, ["2.0", "1.5", "1.0"])
        add_opt("Sincronización Vertical (V-Sync):", self.vsync_enabled, ["on", "off"])
        add_sw("PGXP Subpixel Geometry Correction:", self.pgxp_enabled)
        add_sw("PGXP Depth Buffer 32-bit:", self.pgxp_depth)
        add_sw("Corrección de Perspectiva en Texturas:", self.perspective_enabled)

    def build_textures_tab(self, tab):
        frame = ctk.CTkFrame(tab, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=16, pady=12)

        s_row = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        s_row.pack(fill="x", pady=4)
        ctk.CTkLabel(s_row, text="Shader de Post-Procesado:", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkOptionMenu(s_row, values=["shaders/hd_smooth_sharp.pfx", "shaders/xbrz_hd.pfx", "shaders/remaster_cinematic.pfx", "shaders/crt_scanlines.pfx", "none"],
                          variable=self.post_shader, fg_color=C_CARD_BG, button_color=C_ORANGE,
                          button_hover_color=C_ORANGE_HOVER, width=240).pack(side="right", padx=14)

        r1 = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        r1.pack(fill="x", pady=4)
        ctk.CTkLabel(r1, text="Inyección de Texturas HD (Formato DuckStation):", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkSwitch(r1, text="", variable=self.hd_textures_enabled, progress_color=C_ORANGE).pack(side="right", padx=14)

        r2 = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        r2.pack(fill="x", pady=4)
        ctk.CTkLabel(r2, text="Texture Dumper (Volcar texturas VRAM a disco):", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkSwitch(r2, text="", variable=self.texture_dump_enabled, progress_color=C_ORANGE).pack(side="right", padx=14)

        btn_box = ctk.CTkFrame(frame, fg_color="transparent")
        btn_box.pack(fill="x", pady=14)
        ctk.CTkButton(btn_box, text="🇪🇸 Aplicar Parches Castellano (xdelta)", font=ctk.CTkFont(size=12, weight="bold"),
                      fg_color=C_GREEN, hover_color="#16a34a", text_color="#000000",
                      command=self.run_patcher).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_box, text="📁 Carpeta Texturas HD", font=ctk.CTkFont(size=12, weight="bold"),
                      fg_color=C_BG_DEEP, hover_color=C_CARD_HOVER, border_width=1, border_color=C_BORDER,
                      command=self.open_replacements_dir).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_box, text="⚡ Instalar Pack HD (.zip/.rar/.7z)", font=ctk.CTkFont(size=12, weight="bold"),
                      fg_color=C_ORANGE, hover_color=C_ORANGE_HOVER, text_color="#000000",
                      command=self.run_texture_installer).pack(side="left")

    def build_controls_tab(self, tab):
        frame = ctk.CTkFrame(tab, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=16, pady=12)

        row_a = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        row_a.pack(fill="x", pady=4)
        ctk.CTkLabel(row_a, text="Audio SPU HQ 48 kHz (Interpolación Gaussiana):", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkSwitch(row_a, text="", variable=self.spu_hq_enabled, progress_color=C_ORANGE).pack(side="right", padx=14)

        row_c = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=6, border_width=1, border_color=C_BORDER)
        row_c.pack(fill="x", pady=4)
        ctk.CTkLabel(row_c, text="Modo de Mando:", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkOptionMenu(row_c, values=["digital", "analog"], variable=self.analog_mode,
                          fg_color=C_CARD_BG, button_color=C_ORANGE, button_hover_color=C_ORANGE_HOVER, width=160).pack(side="right", padx=14)

        map_box = ctk.CTkFrame(frame, fg_color=C_BG_DEEP, corner_radius=8, border_width=1, border_color=C_BORDER)
        map_box.pack(fill="x", pady=10)
        ctk.CTkLabel(map_box, text="MAPA DE CONTROLES (POLICENAUTS):", font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=C_CYAN).pack(anchor="w", padx=14, pady=(8, 4))
        for line in [
            "• Mover cursor / Selección: Flechas / W A S D  |  Cruceta / Stick Izquierdo",
            "• Confirmar / Examinar / Disparar: Z / Espacio  |  A (Xbox) / Cruz (PS)",
            "• Cancelar / Menú rápido: X / C  |  B (Xbox) / Círculo (PS)",
            "• Pausa / Opciones del juego: Enter  |  Start",
            "• Cambio de Disco / Ajustes del Emulador: F1  |  Pantalla Completa: F11 / Alt+Enter",
        ]:
            ctk.CTkLabel(map_box, text=line, font=ctk.CTkFont(size=11), text_color=C_TEXT_MUTED, anchor="w").pack(fill="x", padx=14, pady=2)

    def run_patcher(self):
        bat = GAME_WORK_DIR / "APLICAR_PARCHES_CASTELLANO.bat"
        if not bat.exists():
            bat = BASE_DIR / "APLICAR_PARCHES_CASTELLANO.bat"
        if bat.exists() and os.name == "nt":
            subprocess.Popen(["cmd.exe", "/c", str(bat)], cwd=str(bat.parent))

    def open_replacements_dir(self):
        target = GAME_WORK_DIR / "mods" / "texture-packs" / "SLPS-00215" / "replacements"
        target.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(target))

    def run_texture_installer(self):
        bat = GAME_WORK_DIR / "INSTALAR_PACK_TEXTURAS_HD.bat"
        if not bat.exists():
            bat = BASE_DIR / "INSTALAR_PACK_TEXTURAS_HD.bat"
        if bat.exists() and os.name == "nt":
            subprocess.Popen(["cmd.exe", "/c", str(bat)], cwd=str(bat.parent))

    def save_settings(self):
        disc_id = self.selected_disc.get()
        disc_cue = self.resolve_disc_cue(disc_id)
        fs_mode = self.game_fullscreen.get()
        shader_val = "" if self.post_shader.get() in ("none", "Sin shader", "") else self.post_shader.get()

        targets = [GAME_WORK_DIR]
        if (BASE_DIR / "build-release").exists() and (BASE_DIR / "build-release") not in targets:
            targets.append(BASE_DIR / "build-release")

        for target_dir in targets:
            toml_path = target_dir / "game.toml"
            if toml_path.exists():
                try:
                    lines = toml_path.read_text(encoding="utf-8").splitlines(keepends=True)
                    new_lines = []
                    cur_section = ""
                    for line in lines:
                        sl = line.strip()
                        if sl.startswith("[") and sl.endswith("]"):
                            cur_section = sl[1:-1].strip()
                        if cur_section == "game" and sl.startswith("disc ="):
                            new_lines.append(f'disc = "{disc_cue}"\n')
                        elif cur_section == "video" and sl.startswith("fullscreen ="):
                            new_lines.append(f'fullscreen = {fs_mode}\n')
                        elif cur_section == "video" and sl.startswith("aspect_ratio ="):
                            new_lines.append(f'aspect_ratio = "{self.aspect_ratio.get()}"\n')
                        elif cur_section == "video" and sl.startswith("internal_resolution ="):
                            new_lines.append(f'internal_resolution = "{self.resolution.get()}"\n')
                        elif cur_section == "video" and sl.startswith("supersample ="):
                            new_lines.append(f'supersample = {self.supersample.get()}\n')
                        elif cur_section == "video" and sl.startswith("geometry_correction ="):
                            new_lines.append(f'geometry_correction = {"true" if self.pgxp_enabled.get() else "false"}\n')
                        elif cur_section == "video" and sl.startswith("pgxp_depth_buffer ="):
                            new_lines.append(f'pgxp_depth_buffer = {"true" if self.pgxp_depth.get() else "false"}\n')
                        elif cur_section == "video" and sl.startswith("perspective_texturing ="):
                            new_lines.append(f'perspective_texturing = {"true" if self.perspective_enabled.get() else "false"}\n')
                        elif cur_section == "video" and sl.startswith("post_shader ="):
                            new_lines.append(f'post_shader = "{shader_val}"\n')
                        elif cur_section == "video" and sl.startswith("texture_filtering ="):
                            new_lines.append(f'texture_filtering = "{self.text_upscale.get()}"\n')
                        elif cur_section == "video" and sl.startswith("vsync ="):
                            new_lines.append(f'vsync = "{self.vsync_enabled.get()}"\n')
                        elif cur_section == "audio" and sl.startswith("spu_hq ="):
                            new_lines.append(f'spu_hq = {"true" if self.spu_hq_enabled.get() else "false"}\n')
                        elif cur_section == "controller" and sl.startswith("default_mode ="):
                            new_lines.append(f'default_mode = "{self.analog_mode.get()}"\n')
                        else:
                            new_lines.append(line)
                    toml_path.write_text("".join(new_lines), encoding="utf-8")
                except Exception:
                    pass

            try:
                settings_path = target_dir / "settings.toml"
                settings_content = f"""[video]
fullscreen = {fs_mode}
aspect_ratio = "{self.aspect_ratio.get()}"
internal_resolution = "{self.resolution.get()}"
supersample = {self.supersample.get()}
geometry_correction = {"true" if self.pgxp_enabled.get() else "false"}
pgxp_depth_buffer = {"true" if self.pgxp_depth.get() else "false"}
perspective_texturing = {"true" if self.perspective_enabled.get() else "false"}
post_shader = "{shader_val}"
vsync = "{self.vsync_enabled.get()}"

[audio]
spu_hq = {"true" if self.spu_hq_enabled.get() else "false"}

[controller]
p1_device = "0300fa675e040000130b000023057801"
p1_mode = "{self.analog_mode.get()}"
p1_deadzone = 3276
multitap = false
multitap_analog = false
deadzone = 3276
default_mode = "{self.analog_mode.get()}"
"""
                settings_path.write_text(settings_content, encoding="utf-8")
            except Exception:
                pass

        save_mod_state(
            targets,
            self.hd_textures_enabled.get(),
            self.texture_dump_enabled.get(),
            shader_val,
            self.text_upscale.get(),
            self.window_smoothing.get(),
        )

    def launch_game(self):
        disc_id = self.selected_disc.get()
        disc_cue = self.resolve_disc_cue(disc_id)
        if not (GAME_WORK_DIR / disc_cue).exists():
            messagebox.showerror(
                "Falta la imagen del disco",
                f"No se encontró el disco traducido en:\n{GAME_WORK_DIR / 'disc'}\n\n"
                "Copia tus ISOs japonesas (.bin, .bin.ecm o .chd) en disc\\ y pulsa 'Aplicar Parches Castellano' "
                "(o ejecuta APLICAR_PARCHES_CASTELLANO.bat)."
            )
            return

        self.save_settings()
        target_exe = PC_EXE if disc_id == 3 else GAME_EXE
        if not target_exe.exists():
            messagebox.showerror("Error", f"No se encontró el ejecutable:\n{target_exe}")
            return

        cmd = [str(target_exe)]
        if self.game_fullscreen.get() != 0:
            cmd.append("--fullscreen")
        cmd.append("--no-launcher")

        env = os.environ.copy()
        env["PSX_HLE_SCHEDULER"] = "1"
        if self.aspect_ratio.get() != "4:3":
            env["PSX_WS_FORCE_3D"] = "1"
        shader_val = "" if self.post_shader.get() in ("none", "Sin shader", "") else self.post_shader.get()
        if shader_val:
            shader_abs = (GAME_WORK_DIR / shader_val).resolve()
            if shader_abs.exists():
                env["PSX_POST_SHADER"] = str(shader_abs).replace("\\", "/")
        else:
            env["PSX_POST_SHADER"] = ""

        try:
            subprocess.Popen(cmd, cwd=str(GAME_WORK_DIR), env=env)
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error al iniciar", f"No se pudo iniciar el juego:\n{e}")

if __name__ == "__main__":
    app = PolicenautsModernLauncher()
    if any(arg in sys.argv for arg in ["--play", "--direct", "--direct-play"]):
        app.after(150, app.launch_game)
    app.mainloop()
