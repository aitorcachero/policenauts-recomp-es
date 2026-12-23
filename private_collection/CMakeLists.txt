cmake_minimum_required(VERSION 3.20)
if(NOT DEFINED PSXRECOMP_ROOT)
    set(PSXRECOMP_ROOT "G:/Proyectos/decomp-ps1/psxrecomp" CACHE PATH "Path to psxrecomp")
endif()

project(PolicenautsPrivateCollection LANGUAGES C CXX)

set(PSX_SETUP_WIZARD OFF CACHE BOOL "Disable wizard" FORCE)
set(PSX_GL_BATCH_IMPL "HLE" CACHE STRING "OpenGL textured batching" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "NONE"
    WINDOW_TITLE "Policenauts Private Collection"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 1
    APP_ICON "${PSXRECOMP_ROOT}/assets/psxrecomp.ico"
    GEN_MARKER "generated/SLPS_002.28_dispatch.c"
    GEN_FULL_GLOB "generated/SLPS_002.28_full_*.c"
)
