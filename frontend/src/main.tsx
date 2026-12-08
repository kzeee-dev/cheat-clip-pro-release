import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Capacitor } from '@capacitor/core'
import { LanguageProvider } from './locales'
import { probeWhisperVulkan } from './services/whisperBridge'
import './index.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <LanguageProvider>
      <App />
    </LanguageProvider>
  </StrictMode>,
)

if (Capacitor.isNativePlatform()) {
  void probeWhisperVulkan().catch((error) => {
    console.warn('[CCP][WhisperVulkanProbe] unavailable', error)
  })
}
