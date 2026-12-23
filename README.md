<p align="center">
  <img src="assets/img/poster.png" alt="Policenauts Recompiled — Edición Castellano" width="760">
</p>

# Policenauts Recompiled — Edición Castellano (`SLPS-00215` / `SLPS-00216` / `SLPS-00228`)

Port nativo para PC (**Windows x64**) de **Policenauts** (PS1) creado mediante recompilación estática **MIPS → C/C++** con `psxrecomp`, **SDL3** y **OpenGL 3.3**, con **parcheador automático al castellano (`xdelta3`)** integrado para los 3 discos:

- **Disco 1 (`SLPS-00215`)** — *Policenauts (Disc 1)*
- **Disco 2 (`SLPS-00216`)** — *Policenauts (Disc 2)*
- **Private Collection (`SLPS-00228`)** — *Policenauts: Private Collection* (compilado en ejecutable nativo independiente)

---

## Características Principales

- **Ejecución Nativa PC (60 FPS NTSC):** Sin emulador clásico de PS1; código MIPS recompilado estáticamente a nativo x64.
- **Parcheador Automático al Castellano en 1 Clic (`APLICAR_PARCHES_CASTELLANO.bat`):**
  - Incluye los 3 parches `.xdelta` de la traducción al español junto con `xdelta3`, `unecm` y `chdman`.
  - Acepta tus ISOs japonesas originales en formato `.bin/.cue`, `.bin.ecm`, `.7z`, `.zip` o `.chd`, las descomprime/decodifica y las parchea automáticamente al castellano verificando checksums.
- **Master Launcher Moderno (`Policenauts_Launcher.exe`):**
  - Selector directo entre **Disco 1**, **Disco 2** y **Private Collection**.
  - **5 Presets en 1 clic:**
    - **🌟 HD Suave + Nítido (`4:3`):** Shader de 1 pasada (`hd_smooth_sharp.pfx`: *de-blur* adaptativo + **AMD FidelityFX CAS** sin halos) respetando la proporción 2D original.
    - **📐 HD Suave `16:9`:** Pantalla completa sin franjas laterales con el mismo suavizado + enfoque HD.
    - **📺 CRT Retro 1996:** Scanlines Trinitron clásicas (`shaders/crt_scanlines.pfx`).
    - **⚡ 4K + CAS Shader:** Renderizado interno 4K SSAA `2.0x` + escalado **xBR** + *Remaster Cinematic*.
    - **🛡️ Modo Compatible:** Ventana `720p` ligera para PCs antiguos.
  - **Shaders xBR / xBRZ incluidos (`shaders/xbrz_hd.pfx`, `texture_filtering = "xbr"`):** Escalado *pixel-art* disponible desde la pestaña de **Vídeo** y **Texturas y Shaders** del launcher.
- **Audio SPU HQ (48 kHz) con `float-shadow`:** Búfer ajustado (`220 ms`) para sonido limpio en voces, música y cinemáticas FMV.
- **Soporte de Texturas HD (formato DuckStation):** Carpeta `mods/texture-packs/` y *Texture Dumper* integrados desde el launcher.
- **OpenBIOS Integrado:** No requiere BIOS propietaria de Sony para arrancar.

---

## Checksums de Verificación (ISOs Requeridas)

### 1. ISOs Japonesas Originales (Entrada para el Parcheador)

| Disco | Serial | Tamaño (`.bin`) | MD5 |
| :--- | :--- | :---: | :--- |
| **Disco 1** | `SLPS-00215` | `759,103,296` bytes | `fea7dc633f420a1f5fea8e3e632d6a92` |
| **Disco 2** | `SLPS-00216` | `759,103,296` bytes | `387c3719260194e4e6c975c0614b0dec` |
| **Private Collection** | `SLPS-00228` | `613,864,944` bytes | `e231ba723a8738ac473827e9789ba76a` |

### 2. ISOs Parcheadas al Castellano (Salida tras aplicar `.xdelta`)

| Disco | Serial | MD5 | SHA-1 | CRC32 |
| :--- | :--- | :--- | :--- | :--- |
| **Disco 1 (ES)** | `SLPS-00215` | `e469500fb70de336767c72b48e95b2e4` | `1d74891c670a2abfa8fa6f63579dbfc795f2a6c3` | `d1c2d5ff` |
| **Disco 2 (ES)** | `SLPS-00216` | `1a0bb9e89ec7a19bd892baad5e7f7282` | `c9a94aa6286c7f926834864f4c0e6cef4b6116d0` | `e1de7828` |
| **Private Collection (ES)** | `SLPS-00228` | `e0f8de0d9d725053be53027c6319b347` | `0336c0b99b0625b57092f0e1a582d250d2eb8909` | `6052a36b` |

---

## Instalación y Uso Rápido (Release Windows x64)

1. Descarga `Policenauts_Recompiled_v1.0_Windows_x64.zip` desde la sección **Releases** y descomprímelo en una carpeta.
2. Coloca tus copias legales de las **ISOs japonesas** (en `.bin/.cue`, `.bin.ecm`, `.7z`, `.zip` o `.chd`) dentro de la carpeta `disc/`.
3. Ejecuta **`APLICAR_PARCHES_CASTELLANO.bat`** (o haz clic en **"Aplicar Parches al Castellano"** dentro del Launcher). Se extraerán y parchearán automáticamente los 3 discos.
4. Abre **`Policenauts_Launcher.exe`** (o **`JUGAR_POLICENAUTS.bat`**), elige tu preset gráfico y pulsa **JUGAR**.

---

## Compilación desde el Código Fuente

```powershell
# Requiere CMake >= 3.20, Clang/MSVC y el SDK psxrecomp en ../psxrecomp
cmake -S . -B build-release -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build-release --target psx-runtime -j 8
```

---

## Créditos y Reconocimientos

- **Traducción al castellano (`v1.0`):** Agradecimiento especial a **[johanderohan](https://github.com/johanderohan/policenauts-traduccion-es/releases/tag/v1.0)** por el enorme trabajo de traducción al español de *Policenauts* (parches `.xdelta` v1.0 utilizados por el parcheador integrado).

---

## Aviso Legal

Este repositorio **no incluye** ROMs comerciales, ISOs ni BIOS propietarias de Sony. Se distribuye únicamente el código generado/adaptado, los scripts del launcher, shaders, utilidades de parcheo (`xdelta3` / `unecm`), OpenBIOS libre y los parches de traducción `.xdelta`. Necesitas tus copias originales japonesas de *Policenauts* para generar los discos parcheados.
