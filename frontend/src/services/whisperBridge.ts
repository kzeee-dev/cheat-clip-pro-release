import { Capacitor } from '@capacitor/core';
import { WhisperBridge, type WhisperVulkanProbe } from '../../capacitor-plugins/whisper-bridge/src';

export async function probeWhisperVulkan(): Promise<WhisperVulkanProbe> {
  if (!Capacitor.isNativePlatform()) {
    return {
      nativeLoaded: false,
      sdkInt: 0,
      backend: 'unavailable',
      devices: [],
      error: 'Whisper Vulkan probe is available only in the Android app',
    };
  }

  const response = await WhisperBridge.probeVulkan();
  const result = JSON.parse(response.raw) as WhisperVulkanProbe;
  window.dispatchEvent(new CustomEvent('ccp:whisper-vulkan-probe', { detail: result }));
  console.info('[CCP][WhisperVulkanProbe]', result);
  return result;
}
