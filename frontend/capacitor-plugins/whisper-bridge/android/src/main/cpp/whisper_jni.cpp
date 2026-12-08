#include <jni.h>
#include <string>
#include <sstream>
#include <vector>
#include <ggml-backend.h>

static const char * device_type_name(enum ggml_backend_dev_type type) {
    switch (type) {
        case GGML_BACKEND_DEVICE_TYPE_CPU: return "cpu";
        case GGML_BACKEND_DEVICE_TYPE_GPU: return "gpu";
        case GGML_BACKEND_DEVICE_TYPE_IGPU: return "integrated-gpu";
        case GGML_BACKEND_DEVICE_TYPE_ACCEL: return "accelerator";
        case GGML_BACKEND_DEVICE_TYPE_META: return "meta";
        default: return "unknown";
    }
}

static std::string json_escape(const char * input) {
    std::ostringstream out;
    for (const unsigned char c : std::string(input ? input : "")) {
        switch (c) {
            case '"': out << "\\\""; break;
            case '\\': out << "\\\\"; break;
            case '\n': out << "\\n"; break;
            case '\r': out << "\\r"; break;
            case '\t': out << "\\t"; break;
            default:
                if (c < 0x20) {
                    const char hex[] = "0123456789abcdef";
                    out << "\\u00" << hex[c >> 4] << hex[c & 0x0f];
                } else {
                    out << static_cast<char>(c);
                }
        }
    }
    return out.str();
}

extern "C" JNIEXPORT jstring JNICALL
Java_com_kzeee_cheatclippro_whisper_WhisperBridgePlugin_nativeProbeVulkan(
    JNIEnv * env, jclass) {
    std::ostringstream json;
    std::vector<std::string> devices;
    bool has_vulkan_device = false;

    const size_t count = ggml_backend_dev_count();
    for (size_t i = 0; i < count; ++i) {
        ggml_backend_dev_t dev = ggml_backend_dev_get(i);
        if (!dev) continue;

        const char * name = ggml_backend_dev_name(dev);
        const char * description = ggml_backend_dev_description(dev);
        ggml_backend_reg_t reg = ggml_backend_dev_backend_reg(dev);
        const char * backend_name = reg ? ggml_backend_reg_name(reg) : "";
        const auto type = ggml_backend_dev_type(dev);

        if (backend_name && std::string(backend_name).find("Vulkan") != std::string::npos &&
            (type == GGML_BACKEND_DEVICE_TYPE_GPU || type == GGML_BACKEND_DEVICE_TYPE_IGPU)) {
            has_vulkan_device = true;
        }

        std::ostringstream item;
        item << "{\"name\":\"" << json_escape(name)
             << "\",\"description\":\"" << json_escape(description)
             << "\",\"type\":\"" << device_type_name(type)
             << "\",\"backend\":\"" << json_escape(backend_name) << "\"}";
        devices.push_back(item.str());
    }

    json << "{\"nativeLoaded\":true,\"backend\":\""
         << (has_vulkan_device ? "vulkan" : "unavailable")
         << "\",\"deviceCount\":" << devices.size() << ",\"devices\":[";
    for (size_t i = 0; i < devices.size(); ++i) {
        if (i) json << ",";
        json << devices[i];
    }
    json << "],\"inferenceVerified\":false}";
    const std::string result = json.str();
    return env->NewStringUTF(result.c_str());
}
