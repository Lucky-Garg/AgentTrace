cmake_minimum_required(VERSION 3.16)
project(conflict_resolver VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Build as a shared library so Python ctypes can load it
add_library(conflict_resolver SHARED
    conflict_resolver.cpp
)

# Ensure symbols are exported on all platforms
target_compile_options(conflict_resolver PRIVATE
    $<$<CXX_COMPILER_ID:GNU>:-fvisibility=hidden>
    $<$<CXX_COMPILER_ID:Clang>:-fvisibility=hidden>
)

# Strip debug symbols in Release builds
set_target_properties(conflict_resolver PROPERTIES
    CXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN ON
)

# Output the DLL/SO directly into the parent backend/ directory for easy import
set_target_properties(conflict_resolver PROPERTIES
    RUNTIME_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/../backend"  # .dll on Windows
    LIBRARY_OUTPUT_DIRECTORY "${CMAKE_SOURCE_DIR}/../backend"  # .so on Linux/Mac
)

install(TARGETS conflict_resolver
    LIBRARY DESTINATION lib
    RUNTIME DESTINATION bin
)
