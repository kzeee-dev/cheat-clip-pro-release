from pathlib import Path

p = Path("frontend/src/App.tsx")
s = p.read_text()

patches = [
(
"import type { AnalyzeResponse, ViralClip, RenderSettings, BatchRenderProgress } from './types';",
"import type { AnalyzeResponse, ViralClip, RenderSettings, BatchRenderProgress, TranscriptLine } from './types';"
),
(
"  const [result, setResult] = useState<AnalyzeResponse | null>(null);\n  const [activeClip, setActiveClip] = useState<ViralClip | null>(null);",
"""  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  // Translation is separate; original transcript is never modified.
  const [translatedTranscript, setTranslatedTranscript] = useState<TranscriptLine[]>([]);
  const [useTranslatedSubtitles, setUseTranslatedSubtitles] = useState(false);
  const [translationTarget, setTranslationTarget] = useState(() =>
    localStorage.getItem('cheat_clip_translation_target') || 'Indonesian'
  );
  const [isTranslating, setIsTranslating] = useState(false);
  const [translationError, setTranslationError] = useState<string | null>(null);
  const [activeClip, setActiveClip] = useState<ViralClip | null>(null);"""
),
(
"  const [expandedClipIndex, setExpandedClipIndex] = useState<number | null>(null);\n",
"""  const [expandedClipIndex, setExpandedClipIndex] = useState<number | null>(null);

  useEffect(() => {
    setTranslatedTranscript([]);
    setUseTranslatedSubtitles(false);
    setTranslationError(null);
  }, [result?.video_id]);
"""
),
(
"  const handleStartBatchRender = async (settings: RenderSettings, forceProceed = false) => {",
"""  const handleTranslateTranscript = async () => {
    if (!result?.transcript?.length) {
      setTranslationError('Belum ada transkrip untuk diterjemahkan.');
      return;
    }

    const provider = apiProvider;
    const cleanKey = (provider === 'gemini' ? apiKey : openRouterKey).trim();
    if (!cleanKey) {
      setTranslationError(
        provider === 'gemini'
          ? 'Gemini API key belum diisi di AI Engine Settings.'
          : 'OpenRouter API key belum diisi di AI Engine Settings.'
      );
      return;
    }

    setIsTranslating(true);
    setTranslationError(null);

    try {
      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        ...(provider === 'gemini'
          ? { 'X-Gemini-API-Key': cleanKey }
          : { 'X-OpenRouter-API-Key': cleanKey }),
      };

      const response = await fetch(apiUrl('/api/translate-transcript'), {
        method: 'POST',
        headers,
        body: JSON.stringify({
          transcript: result.transcript,
          target_language: translationTarget,
          provider,
          model: provider === 'gemini' ? selectedModel : openRouterModel,
        }),
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Terjemahan gagal diproses.');
      if (!Array.isArray(data.translations) ||
          data.translations.length !== result.transcript.length) {
        throw new Error('Jumlah baris hasil terjemahan tidak cocok dengan transkrip asli.');
      }

      setTranslatedTranscript(data.translations as TranscriptLine[]);
      setUseTranslatedSubtitles(true);
      setTranslationError(null);
    } catch (err: any) {
      setTranslationError(err?.message || 'Terjadi kesalahan saat menerjemahkan.');
    } finally {
      setIsTranslating(false);
    }
  };

  const handleStartBatchRender = async (settings: RenderSettings, forceProceed = false) => {"""
),
(
"    const isClientMode = settings.renderMode !== 'merged' && (settings.hardwareAccel === 'browser_wasm' || (!isMobileDevice() && (settings.hardwareAccel === 'client_gpu' || settings.renderEngine === 'client' || (sourceMode === 'upload' && Boolean(uploadedVideoFile)))));",
"    const isClientMode = !useTranslatedSubtitles && settings.renderMode !== 'merged' && (settings.hardwareAccel === 'browser_wasm' || (!isMobileDevice() && (settings.hardwareAccel === 'client_gpu' || settings.renderEngine === 'client' || (sourceMode === 'upload' && Boolean(uploadedVideoFile)))));"
),
(
"          transcript: result.transcript,\n",
"""          transcript: result.transcript,
          translated_transcript: useTranslatedSubtitles ? translatedTranscript : undefined,
          use_translated_subtitles: useTranslatedSubtitles,
"""
),
(
"  const currentSubtitle = result?.transcript?.find(\n    line => currentTime >= (line.start - 0.05) && currentTime <= (line.end + 0.25)\n  );",
"""  const subtitleLines = useTranslatedSubtitles && translatedTranscript.length
    ? translatedTranscript
    : result?.transcript;
  const currentSubtitle = subtitleLines?.find(
    line => currentTime >= (line.start - 0.05) && currentTime <= (line.end + 0.25)
  );"""
),
(
"                        {subtitlesSource === 'manual' && currentSubtitle && (",
"                        {(subtitlesSource === 'manual' || useTranslatedSubtitles) && currentSubtitle && ("
),
(
"""              {subtitlesSource === 'youtube' && (
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', opacity: 0.8, display: 'flex', alignItems: 'flex-start', gap: '0.4rem', marginTop: '0.15rem', lineHeight: '1.4' }}>""",
"""              {subtitlesSource === 'youtube' && result?.transcript?.length ? (
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.7rem', padding: '0.85rem', border: '1px solid var(--border-color)', background: 'rgba(255,255,255,0.025)' }}>
                  <label style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)' }}>
                    Terjemahan subtitle AI
                  </label>
                  <div style={{ display: 'flex', gap: '0.6rem', flexWrap: 'wrap', alignItems: 'center' }}>
                    <select
                      value={translationTarget}
                      onChange={(e) => {
                        setTranslationTarget(e.target.value);
                        localStorage.setItem('cheat_clip_translation_target', e.target.value);
                        setTranslatedTranscript([]);
                        setUseTranslatedSubtitles(false);
                      }}
                      disabled={isTranslating}
                      className="form-input"
                      style={{ flex: '1 1 180px', minWidth: 0 }}
                    >
                      <option value="Indonesian">Bahasa Indonesia</option>
                      <option value="English">English</option>
                      <option value="Japanese">日本語</option>
                      <option value="Korean">한국어</option>
                      <option value="Spanish">Español</option>
                      <option value="French">Français</option>
                      <option value="Portuguese">Português</option>
                      <option value="Arabic">العربية</option>
                    </select>
                    <button
                      type="button"
                      className="duration-btn active"
                      onClick={handleTranslateTranscript}
                      disabled={isTranslating || loading}
                      style={{ padding: '0.65rem 1rem', whiteSpace: 'nowrap' }}
                    >
                      {isTranslating ? 'Menerjemahkan...' : translatedTranscript.length ? 'Terjemahkan ulang' : 'Terjemahkan'}
                    </button>
                  </div>
                  {translatedTranscript.length > 0 && (
                    <label style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', fontSize: '0.85rem', cursor: 'pointer' }}>
                      <input
                        type="checkbox"
                        checked={useTranslatedSubtitles}
                        onChange={(e) => setUseTranslatedSubtitles(e.target.checked)}
                        disabled={isTranslating}
                        style={{ accentColor: 'var(--primary)' }}
                      />
                      Gunakan hasil terjemahan untuk preview dan render
                    </label>
                  )}
                  {translationError && (
                    <span role="alert" style={{ color: 'var(--error, #ef4444)', fontSize: '0.82rem' }}>
                      {translationError}
                    </span>
                  )}
                  <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem', lineHeight: 1.45 }}>
                    Transkrip asli tetap tersimpan. Untuk memasukkan subtitle ke video, pastikan gaya subtitle render tidak disetel ke None.
                  </span>
                </div>
              ) : null}

              {subtitlesSource === 'youtube' && (
                <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', opacity: 0.8, display: 'flex', alignItems: 'flex-start', gap: '0.4rem', marginTop: '0.15rem', lineHeight: '1.4' }}>"""
)
]

for old, new in patches:
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"ABORT: anchor ditemukan {count} kali, seharusnya 1:\n{old[:160]}")

updated = s
for old, new in patches:
    updated = updated.replace(old, new, 1)

p.write_text(updated)
print(f"PATCH OK: {len(patches)} perubahan diterapkan ke {p}")
