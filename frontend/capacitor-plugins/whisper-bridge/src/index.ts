import { registerPlugin } from '@capacitor/core';

export interface WhisperVulkanProbe {
  nativeLoaded: boolean;
  sdkInt: number;
  backend: 'vulkan' | 'unavailable';
  devices: Array<{
    name: string;
    type: string;
    backend: string;
  }>;
  error?: string;
}

export interface WhisperBridgePlugin {
  probeVulkan(): Promise<{ raw: string }>;
}

const WhisperBridge = registerPlugin<WhisperBridgePlugin>('WhisperBridge');

export { WhisperBridge };
