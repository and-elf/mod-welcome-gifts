#
# Standalone, fast TDD build for the mod-welcome-gifts pure core.
# Builds ONLY src/core/ + GoogleTest -- no worldserver, no game lib. Configure + build in seconds:
#
#   cmake -S tests/standalone -B <builddir>
#   cmake --build <builddir> && ctest --test-dir <builddir> --output-on-failure
#
cmake_minimum_required(VERSION 3.16)
project(mod_welcome_gifts_core_tests CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Debug)
endif()

# Match the googletest version AzerothCore pins (src/cmake/googletest-download.cmake).
include(FetchContent)
FetchContent_Declare(
    googletest
    GIT_REPOSITORY https://github.com/google/googletest.git
    GIT_TAG release-1.12.1
)
FetchContent_MakeAvailable(googletest)

set(MODULE_ROOT ${CMAKE_CURRENT_SOURCE_DIR}/../..)
set(CORE_DIR ${MODULE_ROOT}/src/core)
set(SRC_DIR ${MODULE_ROOT}/src)
set(TESTS_DIR ${MODULE_ROOT}/tests)

file(GLOB_RECURSE CORE_SOURCES CONFIGURE_DEPENDS ${CORE_DIR}/*.cpp)
file(GLOB_RECURSE TEST_SOURCES CONFIGURE_DEPENDS ${TESTS_DIR}/*.cpp)

add_executable(welcome_gifts_core_tests ${CORE_SOURCES} ${TEST_SOURCES})
# Include src/ so tests can reference headers as "core/WelcomeGiftPlan.h".
target_include_directories(welcome_gifts_core_tests PRIVATE ${SRC_DIR} ${TESTS_DIR})
target_link_libraries(welcome_gifts_core_tests PRIVATE gtest_main)

# Mirror CI warnings; the core must compile clean.
if(CMAKE_CXX_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(welcome_gifts_core_tests PRIVATE -Wall -Wextra)
endif()

enable_testing()
include(GoogleTest)
gtest_discover_tests(welcome_gifts_core_tests)
