package com.kzeee.cheatclippro.whisper;

import android.os.Build;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

@CapacitorPlugin(name = "WhisperBridge")
public class WhisperBridgePlugin extends Plugin {
    private static boolean nativeLoaded = false;
    private static String loadError = null;

    static {
        if (Build.VERSION.SDK_INT >= 29) {
            try {
                System.loadLibrary("whisper_jni");
                nativeLoaded = true;
            } catch (Throwable error) {
                loadError = error.getClass().getSimpleName() + ": " + error.getMessage();
            }
        } else {
            loadError = "Vulkan native runtime requires Android API 29 or newer";
        }
    }

    private static native String nativeProbeVulkan();

    @PluginMethod
    public void probeVulkan(PluginCall call) {
        JSObject result = new JSObject();
        result.put("nativeLoaded", nativeLoaded);
        result.put("sdkInt", Build.VERSION.SDK_INT);

        if (!nativeLoaded) {
            result.put("backend", "unavailable");
            result.put("devices", "[]");
            result.put("error", loadError == null ? "Native library unavailable" : loadError);
            call.resolve(result);
            return;
        }

        try {
            result.put("raw", nativeProbeVulkan());
            call.resolve(result);
        } catch (Throwable error) {
            result.put("backend", "unavailable");
            result.put("devices", "[]");
            result.put("error", error.getClass().getSimpleName() + ": " + error.getMessage());
            call.resolve(result);
        }
    }
}
