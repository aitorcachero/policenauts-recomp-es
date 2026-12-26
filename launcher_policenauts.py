import os
import sys
import subprocess
import tkinter as tk
from tkinter import messagebox, filedialog
from pathlib import Path
from PIL import Image, ImageEnhance, ImageDraw, ImageTk
import customtkinter as ctk

# --- Rutas de trabajo ---
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

GAME_WORK_DIR = BASE_DIR
if not (GAME_WORK_DIR / "game.toml").exists() and (BASE_DIR / "build-release" / "game.toml").exists():
    GAME_WORK_DIR = BASE_DIR / "build-release"

GAME_EXE = GAME_WORK_DIR / "Policenauts_Recompiled.exe"
if not GAME_EXE.exists():
    alt = GAME_WORK_DIR / "Policenauts_Recompiled__Castellano_.exe"
    if alt.exists():
        GAME_EXE = alt
if not GAME_EXE.exists():
    alt2 = GAME_WORK_DIR / "Policenauts.exe"
    if alt2.exists():
        GAME_EXE = alt2

PC_EXE = GAME_WORK_DIR / "Policenauts_Private_Collection.exe"
if not PC_EXE.exists():
    alt_pc = BASE_DIR / "private_collection" / "build-release" / "Policenauts_Private_Collection.exe"
    if alt_pc.exists():
        PC_EXE = alt_pc

DISC_DIR = GAME_WORK_DIR / "disc"
SAVES_DIR = GAME_WORK_DIR / "saves"
PATCH_SCRIPT = BASE_DIR / "tools" / "patcher_policenauts.py"
PATCH_BAT = BASE_DIR / "APLICAR_PARCHES_CASTELLANO.bat"
TEX_INSTALL_SCRIPT = BASE_DIR / "tools" / "installer_texture_pack.py"

# --- Paleta Estilo Screamer (Navy Profundo + Amarillo Dorado) ---
C_BG_NAVY      = "#0C1424"
C_BG_CARD      = "#101B30"
C_BG_INPUT     = "#0A1120"
C_CARD_HOVER   = "#162440"
C_BORDER       = "#223454"
C_GOLD         = "#F5B800"
C_GOLD_HOVER   = "#FFCA28"
C_GOLD_DIM     = "#6E5410"
C_TEXT_WHITE   = "#F4F7FC"
C_TEXT_MUTED   = "#8A9BB8"
C_GREEN        = "#3CE37D"
C_RED          = "#FF5C5C"

def parse_toml(path: Path) -> dict:
    data = {}
    if not path.exists():
        return data
    section = ""
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            if section not in data:
                data[section] = {}
            continue
        if "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip()
            if v.startswith('"') and v.endswith('"'):
                v = v[1:-1]
            elif v.startswith("'") and v.endswith("'"):
                v = v[1:-1]
            if section:
                data[section][k] = v
            else:
                data[k] = v
    return data

def save_mod_state(work_dirs: list, hd_textures_enabled: bool, dump_enabled: bool, shader_val: str = "", tex_filt: str = "nearest", sharp_mode: str = "smooth"):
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
            elif "xbrz" in str(shader_val).lower():
                sharp_mode = "sharp"
                tex_filt = "nearest"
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
        self.title("Policenauts Recompiled — Edición Castellano")
        self.configure(fg_color=C_BG_NAVY)
        self.geometry("1160x720")
        self.minsize(960, 620)
        self.after(10, lambda: self.state("zoomed"))

        for ic in (BASE_DIR / "assets" / "img" / "icon.ico", GAME_WORK_DIR / "assets" / "img" / "icon.ico"):
            if ic.exists():
                try:
                    self.iconbitmap(str(ic))
                    break
                except Exception:
                    pass

        self.is_fullscreen = False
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
        self.mouse_enabled = tk.BooleanVar(value=True)
        self.hd_textures_enabled = tk.BooleanVar(value=True)
        self.texture_dump_enabled = tk.BooleanVar(value=False)
        self.active_look = tk.StringVar(value="enhanced")
        self.current_tab = "play"

        self.load_existing_toml()
        self.build_ui()

    def toggle_fullscreen(self, event=None):
        self.is_fullscreen = not self.is_fullscreen
        self.attributes("-fullscreen", self.is_fullscreen)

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
                if "device" in c: self.mouse_enabled.set(c["device"].lower() == "mouse")
                elif "p1_device" in c and c["p1_device"].lower() in ("mouse", "gamepad"):
                    self.mouse_enabled.set(c["p1_device"].lower() == "mouse")

    def build_ui(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0, minsize=380)
        self.grid_columnconfigure(1, weight=1)

        # --- PANEL IZQUIERDO: Póster vertical con degradado inferior ---
        left = ctk.CTkFrame(self, fg_color="#070B14", corner_radius=0, width=380)
        left.grid(row=0, column=0, sticky="nsew")
        left.grid_propagate(False)

        self.poster_label = ctk.CTkLabel(left, text="", fg_color="#070B14")
        self.poster_label.place(x=0, y=0, relwidth=1.0, relheight=1.0)
        self._load_poster_image(380, 760)
        left.bind("<Configure>", lambda e: self._load_poster_image(e.width, e.height))

        # Pie del póster sobre degradado
        poster_info = ctk.CTkFrame(left, fg_color="#090F1C", corner_radius=0)
        poster_info.pack(side="bottom", fill="x")
        ctk.CTkLabel(poster_info, text="Policenauts (1996)", font=ctk.CTkFont(family="Segoe UI", size=17, weight="bold"),
                     text_color=C_TEXT_WHITE, anchor="w").pack(fill="x", padx=18, pady=(10, 0))
        ctk.CTkLabel(poster_info, text="1996 · Konami · Edición Castellano\nTraducción: johanderohan (v1.0)",
                     font=ctk.CTkFont(family="Segoe UI", size=11), text_color=C_TEXT_MUTED, justify="left", anchor="w"
                     ).pack(fill="x", padx=18, pady=(2, 14))

        # --- PANEL DERECHO ---
        right = ctk.CTkFrame(self, fg_color=C_BG_NAVY, corner_radius=0)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(2, weight=1)
        right.grid_columnconfigure(0, weight=1)

        # Cabecera con título + rayas diagonales doradas estilo Screamer
        header = ctk.CTkFrame(right, fg_color="transparent", height=80)
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(12, 0))
        header.grid_columnconfigure(0, weight=1)

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(title_col, text="Policenauts",
                     font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold", slant="italic"),
                     text_color=C_TEXT_WHITE).pack(anchor="w")
        self.subtitle_lbl = ctk.CTkLabel(title_col,
                                         text="Listo · SLPS-00215 (Castellano) · Pulsa Jugar o Enter",
                                         font=ctk.CTkFont(family="Segoe UI", size=12), text_color=C_TEXT_MUTED)
        self.subtitle_lbl.pack(anchor="w", pady=(1, 0))

        # Rayas diagonales doradas esquina superior derecha
        stripes = tk.Canvas(header, width=140, height=72, bg=C_BG_NAVY, highlightthickness=0, bd=0)
        stripes.grid(row=0, column=1, sticky="ne")
        stripes.create_polygon(42, 72, 82, 0, 108, 0, 68, 72, fill=C_GOLD, outline="")
        stripes.create_polygon(78, 72, 118, 0, 132, 0, 92, 72, fill=C_GOLD_DIM, outline="")

        # Barra de pestañas minimalista con subrayado dorado
        tab_bar = ctk.CTkFrame(right, fg_color="transparent")
        tab_bar.grid(row=1, column=0, sticky="ew", padx=28, pady=(8, 4))
        self.tab_buttons = {}
        self.tab_lines = {}
        tabs_def = [
            ("play", "Jugar"),
            ("picture", "Imagen"),
            ("shaders", "Shaders y Texturas"),
            ("controls", "Controles"),
        ]
        for tid, tlabel in tabs_def:
            wrap = ctk.CTkFrame(tab_bar, fg_color="transparent")
            wrap.pack(side="left", padx=(0, 24))
            btn = ctk.CTkButton(wrap, text=tlabel, font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                                fg_color="transparent", hover_color=C_BG_CARD,
                                text_color=C_TEXT_WHITE if tid == "play" else C_TEXT_MUTED,
                                width=10, height=28, corner_radius=4,
                                command=lambda t=tid: self.switch_tab(t))
            btn.pack()
            line = ctk.CTkFrame(wrap, height=3, fg_color=C_GOLD if tid == "play" else "transparent", corner_radius=2)
            line.pack(fill="x", pady=(2, 0))
            self.tab_buttons[tid] = btn
            self.tab_lines[tid] = line

        # Contenedor de páginas
        self.pages_container = ctk.CTkFrame(right, fg_color="transparent")
        self.pages_container.grid(row=2, column=0, sticky="nsew", padx=28, pady=(4, 8))
        self.pages_container.grid_rowconfigure(0, weight=1)
        self.pages_container.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for tid, _ in tabs_def:
            f = ctk.CTkFrame(self.pages_container, fg_color="transparent")
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[tid] = f

        self.build_play_page(self.pages["play"])
        self.build_picture_page(self.pages["picture"])
        self.build_shaders_page(self.pages["shaders"])
        self.build_controls_page(self.pages["controls"])
        self.switch_tab("play")

        # Footer inferior: estado + botón dorado inclinado JUGAR
        footer = ctk.CTkFrame(right, fg_color="transparent", height=64)
        footer.grid(row=3, column=0, sticky="ew", padx=28, pady=(4, 20))
        footer.grid_columnconfigure(0, weight=1)

        self.footer_lbl = ctk.CTkLabel(footer, text="La configuración se guarda al pulsar Jugar (Disco 1).",
                                       font=ctk.CTkFont(family="Segoe UI", size=12), text_color=C_TEXT_MUTED)
        self.footer_lbl.grid(row=0, column=0, sticky="w")

        play_canvas = tk.Canvas(footer, width=180, height=48, bg=C_BG_NAVY, highlightthickness=0, bd=0, cursor="hand2")
        play_canvas.grid(row=0, column=1, sticky="e")
        poly_id = play_canvas.create_polygon(14, 0, 180, 0, 166, 48, 0, 48, fill=C_GOLD, outline="")
        txt_id = play_canvas.create_text(90, 24, text="JUGAR", font=("Segoe UI", 16, "bold italic"), fill="#0C1424")
        play_canvas.bind("<Enter>", lambda e: play_canvas.itemconfig(poly_id, fill=C_GOLD_HOVER))
        play_canvas.bind("<Leave>", lambda e: play_canvas.itemconfig(poly_id, fill=C_GOLD))
        play_canvas.bind("<Button-1>", lambda e: self.launch_game())
        self.update_disc_status()

    def _load_poster_image(self, w, h):
        if w < 50 or h < 50:
            return
        if getattr(self, "_last_poster_size", None) == (w, h):
            return
        cands = [BASE_DIR / "assets" / "img" / "poster.png", GAME_WORK_DIR / "assets" / "img" / "poster.png"]
        if hasattr(sys, "_MEIPASS"):
            cands.append(Path(sys._MEIPASS) / "assets" / "img" / "poster.png")
        for cand in cands:
            if cand.exists():
                try:
                    img = Image.open(cand).convert("RGB")
                    iw, ih = img.size
                    target_ratio = w / float(h)
                    src_ratio = iw / float(ih)
                    if src_ratio > target_ratio:
                        new_w = int(ih * target_ratio)
                        left = (iw - new_w) // 2
                        img = img.crop((left, 0, left + new_w, ih))
                    else:
                        new_h = int(iw / target_ratio)
                        top = (ih - new_h) // 2
                        img = img.crop((0, top, iw, top + new_h))
                    img = img.resize((w, h), Image.Resampling.LANCZOS)
                    img = ImageEnhance.Brightness(img).enhance(0.92)
                    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    draw = ImageDraw.Draw(overlay)
                    for y in range(int(h * 0.58), h):
                        alpha = int(235 * ((y - h * 0.58) / (h * 0.42)))
                        draw.line([(0, y), (w, y)], fill=(9, 15, 28, min(245, alpha)))
                    for x in range(int(w * 0.80), w):
                        alpha = int(170 * ((x - w * 0.80) / (w * 0.20)))
                        draw.line([(x, 0), (x, h)], fill=(12, 20, 36, min(180, alpha)))
                    comp = Image.alpha_composite(img.convert("RGBA"), overlay)
                    self._poster_tk = ctk.CTkImage(light_image=comp, dark_image=comp, size=(w, h))
                    self.poster_label.configure(image=self._poster_tk)
                    self._last_poster_size = (w, h)
                except Exception:
                    pass
                break

    def switch_tab(self, tid):
        self.current_tab = tid
        for k, f in self.pages.items():
            if k == tid:
                f.tkraise()
                self.tab_buttons[k].configure(text_color=C_TEXT_WHITE)
                self.tab_lines[k].configure(fg_color=C_GOLD)
            else:
                self.tab_buttons[k].configure(text_color=C_TEXT_MUTED)
                self.tab_lines[k].configure(fg_color="transparent")

    def build_play_page(self, page):
        # 1. Selector de Disco (3 tarjetas con punto dorado)
        ctk.CTkLabel(page, text="Disco / Edición", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_MUTED).pack(anchor="w", pady=(2, 6))

        disc_row = ctk.CTkFrame(page, fg_color="transparent")
        disc_row.pack(fill="x")
        disc_row.grid_columnconfigure((0, 1, 2), weight=1)

        self.disc_cards = {}
        discs_info = [
            (1, "Disco 1", "SLPS-00215 · Castellano"),
            (2, "Disco 2", "SLPS-00216 · Castellano"),
            (3, "Private Collection", "SLPS-00228 · Castellano"),
        ]
        for idx, (did, title, sub) in enumerate(discs_info):
            card = ctk.CTkFrame(disc_row, fg_color=C_BG_CARD, corner_radius=8, border_width=2,
                                border_color=C_GOLD if did == 1 else C_BORDER, height=60)
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 6, 0 if idx == 2 else 6))
            card.grid_propagate(False)

            top_r = ctk.CTkFrame(card, fg_color="transparent")
            top_r.pack(fill="x", padx=12, pady=(10, 0))
            tlbl = ctk.CTkLabel(top_r, text=title, font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                                text_color=C_GOLD if did == 1 else C_TEXT_WHITE)
            tlbl.pack(side="left")
            dot = ctk.CTkLabel(top_r, text="●", font=ctk.CTkFont(size=12), text_color=C_GOLD)
            dot.pack(side="right")
            slbl = ctk.CTkLabel(card, text=sub, font=ctk.CTkFont(family="Segoe UI", size=11),
                                text_color=C_TEXT_MUTED, anchor="w")
            slbl.pack(fill="x", padx=12, pady=(2, 8))

            for w in (card, top_r, tlbl, dot, slbl):
                w.bind("<Button-1>", lambda e, d=did: self.select_disc(d))
            self.disc_cards[did] = (card, tlbl, dot)

        # 2. Carpeta de Discos + Parcheador Automático
        ctk.CTkLabel(page, text="Carpeta de discos y parcheo al castellano",
                     font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_MUTED).pack(anchor="w", pady=(8, 4))

        disc_path_row = ctk.CTkFrame(page, fg_color="transparent")
        disc_path_row.pack(fill="x")
        disc_path_row.grid_columnconfigure(0, weight=1)

        path_box = ctk.CTkFrame(disc_path_row, fg_color=C_BG_INPUT, corner_radius=6, border_width=1, border_color=C_BORDER, height=36)
        path_box.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        path_box.grid_propagate(False)
        ctk.CTkLabel(path_box, text=str(DISC_DIR), font=ctk.CTkFont(family="Consolas", size=11),
                     text_color=C_TEXT_WHITE, anchor="w").pack(fill="both", expand=True, padx=12)

        ctk.CTkButton(disc_path_row, text="Parchear...", width=110, height=36,
                      fg_color=C_BG_CARD, hover_color=C_CARD_HOVER, border_width=1, border_color=C_GOLD,
                      text_color=C_TEXT_WHITE, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                      command=self.run_auto_patcher).grid(row=0, column=1)

        self.disc_status_lbl = ctk.CTkLabel(page, text="", font=ctk.CTkFont(family="Segoe UI", size=11),
                                            text_color=C_GOLD, anchor="w")
        self.disc_status_lbl.pack(fill="x", pady=(4, 0))

        # 3. Aspecto Visual (Look Presets con badge Recommended)
        ctk.CTkLabel(page, text="Aspecto visual", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_MUTED).pack(anchor="w", pady=(8, 4))

        look_row = ctk.CTkFrame(page, fg_color="transparent")
        look_row.pack(fill="x")
        look_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        looks = [
            ("original", "Original 1996", "4:3 clásico, shader CRT\nscanlines Trinitron.", False,
             lambda: self.apply_look("original", "4:3", "1080p", "1.0", "shaders/crt_scanlines.pfx", 1, "bilinear", "smooth")),
            ("enhanced", "HD Suave + Nítido", "4:3 sin estirar, shader\nde-blur + AMD CAS.", True,
             lambda: self.apply_look("enhanced", "4:3", "native", "1.0", "shaders/hd_smooth_sharp.pfx", 1, "nearest", "smooth")),
            ("xbrz", "xBRZ HD 16:9", "16:9 pantalla llena,\nfiltro xBRZ-lv2 HD.", False,
             lambda: self.apply_look("xbrz", "16:9", "native", "1.0", "shaders/xbrz_hd.pfx", 1, "nearest", "sharp")),
            ("custom", "Personalizado", "Ajusta cada opción en\nla pestaña Imagen.", False,
             lambda: self.switch_tab("picture")),
        ]
        self.look_cards = {}
        for idx, (lid, ltitle, ldesc, is_rec, lcmd) in enumerate(looks):
            wrap = ctk.CTkFrame(look_row, fg_color="transparent")
            wrap.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 5, 0 if idx == 3 else 5))

            card = ctk.CTkFrame(wrap, fg_color=C_BG_CARD, corner_radius=8, border_width=2,
                                border_color=C_GOLD if lid == "enhanced" else C_BORDER, height=86)
            card.pack(fill="both", expand=True, pady=(8, 0))
            card.pack_propagate(False)

            tlbl = ctk.CTkLabel(card, text=ltitle, font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                                text_color=C_TEXT_WHITE, anchor="w")
            tlbl.pack(fill="x", padx=12, pady=(12, 2))
            dlbl = ctk.CTkLabel(card, text=ldesc, font=ctk.CTkFont(family="Segoe UI", size=11),
                                text_color=C_TEXT_MUTED, justify="left", anchor="nw")
            dlbl.pack(fill="both", expand=True, padx=12, pady=(0, 8))

            if is_rec:
                badge = ctk.CTkLabel(wrap, text="Recomendado", fg_color=C_GOLD, text_color="#0C1424",
                                     font=ctk.CTkFont(family="Segoe UI", size=10, weight="bold"),
                                     corner_radius=4, height=18, padx=8)
                badge.place(relx=0.5, y=0, anchor="n")

            for w in (card, tlbl, dlbl):
                w.bind("<Button-1>", lambda e, fn=lcmd: fn())
            self.look_cards[lid] = card

        # 4. Guardados (Saves)
        ctk.CTkLabel(page, text="Partidas guardadas (Memory Card)",
                     font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_MUTED).pack(anchor="w", pady=(8, 4))

        save_row = ctk.CTkFrame(page, fg_color="transparent")
        save_row.pack(fill="x")
        save_row.grid_columnconfigure(0, weight=1)

        sbox = ctk.CTkFrame(save_row, fg_color=C_BG_INPUT, corner_radius=6, border_width=1, border_color=C_BORDER, height=36)
        sbox.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        sbox.grid_propagate(False)
        ctk.CTkLabel(sbox, text=str(SAVES_DIR), font=ctk.CTkFont(family="Consolas", size=11),
                     text_color=C_TEXT_WHITE, anchor="w").pack(fill="both", expand=True, padx=12)

        ctk.CTkButton(save_row, text="Abrir...", width=110, height=36,
                      fg_color=C_BG_CARD, hover_color=C_CARD_HOVER, border_width=1, border_color=C_GOLD,
                      text_color=C_TEXT_WHITE, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                      command=self.open_saves_dir).grid(row=0, column=1)

    def select_disc(self, did):
        self.selected_disc.set(did)
        for k, (card, tlbl, dot) in self.disc_cards.items():
            if k == did:
                card.configure(border_color=C_GOLD)
                tlbl.configure(text_color=C_GOLD)
                dot.configure(text_color=C_GOLD)
            else:
                card.configure(border_color=C_BORDER)
                tlbl.configure(text_color=C_TEXT_WHITE)
                dot.configure(text_color=C_BORDER)
        names = {1: "Disco 1 (SLPS-00215)", 2: "Disco 2 (SLPS-00216)", 3: "Private Collection (SLPS-00228)"}
        self.subtitle_lbl.configure(text=f"Listo · {names.get(did, '')} · Pulsa Jugar o Enter")
        self.footer_lbl.configure(text=f"La configuración se guarda al pulsar Jugar ({names.get(did, '')}).")

    def apply_look(self, lid, aspect, res, ss, shader, fs, tex_filt, smoothing):
        self.active_look.set(lid)
        self.aspect_ratio.set(aspect)
        self.resolution.set(res)
        self.supersample.set(ss)
        self.post_shader.set(shader)
        self.game_fullscreen.set(fs)
        self.text_upscale.set(tex_filt)
        self.window_smoothing.set(smoothing)
        for k, card in self.look_cards.items():
            card.configure(border_color=C_GOLD if k == lid else C_BORDER)

    def build_picture_page(self, page):
        def add_opt(lbl, var, vals):
            r = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
            r.pack(fill="x", pady=5)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                         text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
            ctk.CTkOptionMenu(r, values=vals, variable=var, fg_color=C_BG_INPUT, button_color=C_GOLD,
                              button_hover_color=C_GOLD_HOVER, text_color=C_TEXT_WHITE,
                              dropdown_fg_color=C_BG_CARD, width=190,
                              command=lambda *_: self._mark_custom()).pack(side="right", padx=14)

        def add_sw(lbl, var):
            r = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
            r.pack(fill="x", pady=5)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                         text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
            ctk.CTkSwitch(r, text="", variable=var, progress_color=C_GOLD).pack(side="right", padx=14)

        fs_labels = {1: "Pantalla Completa Sin Bordes", 2: "Pantalla Completa Exclusiva", 0: "Modo Ventana"}
        fs_values = {v: k for k, v in fs_labels.items()}
        self.fs_menu_var = tk.StringVar(value=fs_labels.get(self.game_fullscreen.get(), "Pantalla Completa Sin Bordes"))
        self.game_fullscreen.trace_add("write", lambda *_: self.fs_menu_var.set(fs_labels.get(self.game_fullscreen.get(), "Pantalla Completa Sin Bordes")))

        fs_row = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        fs_row.pack(fill="x", pady=5)
        ctk.CTkLabel(fs_row, text="Modo de Pantalla:", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=10)
        ctk.CTkOptionMenu(fs_row, values=list(fs_labels.values()), variable=self.fs_menu_var,
                          command=lambda c: (self.game_fullscreen.set(fs_values.get(c, 1)), self._mark_custom()),
                          fg_color=C_BG_INPUT, button_color=C_GOLD, button_hover_color=C_GOLD_HOVER, width=230).pack(side="right", padx=14)

        add_opt("Relación de Aspecto (4:3 Sin Estirar / 16:9 Lleno):", self.aspect_ratio, ["4:3", "16:9", "21:9"])
        add_opt("Resolución Interna de Renderizado:", self.resolution, ["native", "4k", "1440p", "1080p", "720p"])
        add_opt("Escalado de Textos / Arte 2D:", self.text_upscale, ["nearest", "xbr", "bilinear"])
        add_opt("Escalado Final de Ventana:", self.window_smoothing, ["smooth", "sharp"])
        add_opt("Supersampling (SSAA):", self.supersample, ["1.0", "1.5", "2.0"])
        add_opt("Sincronización Vertical (V-Sync):", self.vsync_enabled, ["on", "off"])
        add_sw("PGXP Subpixel Geometry Correction:", self.pgxp_enabled)
        add_sw("PGXP Depth Buffer 32-bit:", self.pgxp_depth)

    def _mark_custom(self):
        self.active_look.set("custom")
        for k, card in self.look_cards.items():
            card.configure(border_color=C_GOLD if k == "custom" else C_BORDER)

    def build_shaders_page(self, page):
        s_row = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        s_row.pack(fill="x", pady=6)
        ctk.CTkLabel(s_row, text="Shader de Post-Procesado (xBRZ / CAS / CRT):",
                     font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=12)
        ctk.CTkOptionMenu(s_row, values=["shaders/hd_smooth_sharp.pfx", "shaders/xbrz_hd.pfx", "shaders/remaster_cinematic.pfx", "shaders/crt_scanlines.pfx", "none"],
                          variable=self.post_shader, fg_color=C_BG_INPUT, button_color=C_GOLD,
                          button_hover_color=C_GOLD_HOVER, width=240,
                          command=lambda *_: self._mark_custom()).pack(side="right", padx=14)

        for lbl, var in [
            ("Inyección de Texturas HD (Formato DuckStation):", self.hd_textures_enabled),
            ("Texture Dumper (Volcar texturas VRAM a disco):", self.texture_dump_enabled),
        ]:
            r = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
            r.pack(fill="x", pady=6)
            ctk.CTkLabel(r, text=lbl, font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                         text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=12)
            ctk.CTkSwitch(r, text="", variable=var, progress_color=C_GOLD).pack(side="right", padx=14)

        btn_row = ctk.CTkFrame(page, fg_color="transparent")
        btn_row.pack(fill="x", pady=14)
        ctk.CTkButton(btn_row, text="📥 Instalar Pack de Texturas HD (.zip / carpeta)", height=40,
                      fg_color=C_BG_CARD, hover_color=C_CARD_HOVER, border_width=1, border_color=C_GOLD,
                      font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                      command=self.install_texture_pack).pack(side="left", padx=(0, 10))
        ctk.CTkButton(btn_row, text="📂 Abrir Carpeta texture-packs", height=40,
                      fg_color=C_BG_CARD, hover_color=C_CARD_HOVER, border_width=1, border_color=C_BORDER,
                      font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                      command=self.open_texpack_dir).pack(side="left")

    def build_controls_page(self, page):
        r0 = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        r0.pack(fill="x", pady=6)
        ctk.CTkLabel(r0, text="Ratón PS1 (SCPH-1090 — Apuntar y hacer clic):",
                     font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=12)
        ctk.CTkSwitch(r0, text="", variable=self.mouse_enabled, progress_color=C_GOLD).pack(side="right", padx=14)

        r1 = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        r1.pack(fill="x", pady=6)
        ctk.CTkLabel(r1, text="Modo de Mando PS1:", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=12)
        ctk.CTkOptionMenu(r1, values=["digital", "analog"], variable=self.analog_mode,
                          fg_color=C_BG_INPUT, button_color=C_GOLD, button_hover_color=C_GOLD_HOVER, width=180).pack(side="right", padx=14)

        r2 = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        r2.pack(fill="x", pady=6)
        ctk.CTkLabel(r2, text="Audio SPU HQ (48 kHz + Float-Shadow):", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                     text_color=C_TEXT_WHITE).pack(side="left", padx=14, pady=12)
        ctk.CTkSwitch(r2, text="", variable=self.spu_hq_enabled, progress_color=C_GOLD).pack(side="right", padx=14)

        info = ctk.CTkFrame(page, fg_color=C_BG_CARD, corner_radius=8, border_width=1, border_color=C_BORDER)
        info.pack(fill="x", pady=10)
        ctk.CTkLabel(info, text="Controles y Atajos Rápidos (Ratón PS1 / Teclado / Mando NTSC-J)",
                     font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"), text_color=C_GOLD).pack(anchor="w", padx=14, pady=(12, 6))
        txt = (
            "• Ratón PS1: Mover cursor · Clic Izquierdo: Confirmar/Disparar · Clic Derecho: Cancelar\n"
            "• D-Pad / Flechas: Mover cursor · Círculo (C / X): Confirmar · Equis (Z): Cancelar\n"
            "• Start (Enter): Pausa · ESC (en juego): Menú (Reanudar / Cambiar disco / Salir)\n"
            "• F11 / Alt+Enter: Pantalla completa"
        )
        ctk.CTkLabel(info, text=txt, font=ctk.CTkFont(family="Consolas", size=11),
                     text_color=C_TEXT_WHITE, justify="left").pack(anchor="w", padx=14, pady=(0, 14))

    def resolve_disc_cue(self, disc_id: int) -> str:
        if disc_id == 1: return "disc/Policenauts (Spain) (Disc 1) [SLPS-00215].cue"
        if disc_id == 2: return "disc/Policenauts (Spain) (Disc 2) [SLPS-00216].cue"
        return "disc/Policenauts - Private Collection (Spain) [SLPS-00228].cue"

    def update_disc_status(self):
        d1 = (DISC_DIR / "Policenauts (Spain) (Disc 1) [SLPS-00215].bin").exists()
        d2 = (DISC_DIR / "Policenauts (Spain) (Disc 2) [SLPS-00216].bin").exists()
        pc = (DISC_DIR / "Policenauts - Private Collection (Spain) [SLPS-00228].bin").exists()
        found = []
        if d1: found.append("Disco 1")
        if d2: found.append("Disco 2")
        if pc: found.append("Private Collection")
        if found:
            self.disc_status_lbl.configure(text=f"Detectados en castellano: {' · '.join(found)}", text_color=C_GOLD)
        else:
            self.disc_status_lbl.configure(text="Faltan ISOs en castellano: mete tus ISOs japonesas en disc/ y pulsa Parchear...", text_color=C_RED)

    def run_auto_patcher(self):
        if PATCH_BAT.exists():
            subprocess.Popen(["cmd.exe", "/c", "start", "", str(PATCH_BAT)], cwd=str(BASE_DIR))
        elif PATCH_SCRIPT.exists():
            subprocess.Popen([sys.executable, str(PATCH_SCRIPT)], cwd=str(BASE_DIR))
        else:
            messagebox.showerror("Error", "No se encontró el parcheador automático.")
        self.after(3000, self.update_disc_status)

    def install_texture_pack(self):
        if TEX_INSTALL_SCRIPT.exists():
            subprocess.Popen([sys.executable, str(TEX_INSTALL_SCRIPT)], cwd=str(BASE_DIR))
        else:
            p = filedialog.askdirectory(title="Selecciona la carpeta de texturas HD")
            if p:
                messagebox.showinfo("Texturas HD", f"Copia los PNG en:\n{GAME_WORK_DIR / 'mods' / 'texture-packs' / 'SLPS-00215' / 'replacements'}")

    def open_texpack_dir(self):
        tp = GAME_WORK_DIR / "mods" / "texture-packs" / "SLPS-00215" / "replacements"
        tp.mkdir(parents=True, exist_ok=True)
        os.startfile(str(tp))

    def open_saves_dir(self):
        SAVES_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(SAVES_DIR))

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
                        elif cur_section == "controller" and sl.startswith("device ="):
                            new_lines.append(f'device = "{"mouse" if self.mouse_enabled.get() else "gamepad"}"\n')
                        elif cur_section == "controller" and sl.startswith("p1_device ="):
                            new_lines.append(f'p1_device = "{"mouse" if self.mouse_enabled.get() else "gamepad"}"\n')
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
        cue_rel = self.resolve_disc_cue(disc_id)
        cue_abs = GAME_WORK_DIR / cue_rel
        if not cue_abs.exists():
            messagebox.showwarning(
                "Disco en castellano no encontrado",
                f"No se encontró:\n{cue_abs}\n\n"
                "Coloca tu ISO japonesa en la carpeta 'disc/' y pulsa 'Parchear...'."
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
        cmd.append("--mouse" if self.mouse_enabled.get() else "--no-mouse")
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
