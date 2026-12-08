cmake_minimum_required(VERSION 3.22.1)
project(ccp_whisper_jni LANGUAGES C CXX)

set(WHISPER_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../jniLibs/${ANDROID_ABI}")
set(WHISPER_INCLUDE "${CMAKE_CURRENT_SOURCE_DIR}/../include")

foreach(LIB ggml-base ggml ggml-cpu ggml-vulkan whisper parakeet)
    if(NOT EXISTS "${WHISPER_ROOT}/lib${LIB}.so")
        message(FATAL_ERROR "Missing native dependency: ${WHISPER_ROOT}/lib${LIB}.so")
    endif()
    add_library(${LIB} SHARED IMPORTED)
    set_target_properties(${LIB} PROPERTIES IMPORTED_LOCATION "${WHISPER_ROOT}/lib${LIB}.so")
endforeach()

add_library(whisper_jni SHARED whisper_jni.cpp)
target_include_directories(whisper_jni PRIVATE "${WHISPER_INCLUDE}")
target_compile_features(whisper_jni PRIVATE cxx_std_17)

find_library(log-lib log)
find_library(vulkan-lib vulkan)

target_link_options(whisper_jni PRIVATE "-Wl,--no-as-needed")

target_link_libraries(whisper_jni
    PRIVATE
    ggml-base
    ggml-vulkan
    ${vulkan-lib}
    ${log-lib}
)
