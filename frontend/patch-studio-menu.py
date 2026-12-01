from pathlib import Path

p = Path("src/components/ClipStudioSection.tsx")
s = p.read_text()

def replace_once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"GAGAL {label}: ditemukan {n} kecocokan. File belum ditulis.")
    s = s.replace(old, new, 1)

replace_once(
    "  const { t } = useLanguage();",
    "  const { t } = useLanguage();\n  const [activeStudioMenu, setActiveStudioMenu] = useState('edit');",
    "state menu"
)

groups = {
    'group-canvas': "['edit', 'effects'].includes(activeStudioMenu)",
    'group-facecam': "activeStudioMenu === 'edit'",
    'group-title-banner': "activeStudioMenu === 'text'",
    'group-subtitles': "activeStudioMenu === 'captions'",
    'group-bgm': "activeStudioMenu === 'audio'",
    'group-sfx': "activeStudioMenu === 'audio'",
    'group-audio-boost': "activeStudioMenu === 'audio'",
    'group-filename': "activeStudioMenu === 'more'",
    'group-batch-titles': "activeStudioMenu === 'more'",
    'group-checklist': "activeStudioMenu === 'more'",
    'group-hw': "activeStudioMenu === 'more'",
    'export-mode-group group-export-mode': "activeStudioMenu === 'more'",
}

for cls, condition in groups.items():
    old = f'<div className="studio-card-group {cls}">'
    new = f'<div className="studio-card-group {cls}" style={{{{ display: {condition} ? undefined : "none" }}}}>'
    replace_once(old, new, cls)

replace_once(
    """<div className="studio-card-group group-watermark" style={!watermarkEnabled ? { padding: '1rem 1.4rem' } : undefined}>""",
    """<div className="studio-card-group group-watermark" style={{ display: activeStudioMenu === 'overlay' ? undefined : 'none', ...(!watermarkEnabled ? { padding: '1rem 1.4rem' } : {}) }}>""",
    "watermark"
)

toolbar = """            {/* CapCut-style editor toolbar */}
            <nav className="studio-editor-toolbar" aria-label="Menu editor">
              {[
                ['edit', '✂', 'Edit'],
                ['audio', '♫', 'Audio'],
                ['text', 'T', 'Teks'],
                ['effects', '✧', 'Efek'],
                ['overlay', '▣', 'Overlay'],
                ['captions', '▤', 'Keterangan'],
                ['filter', '◐', 'Filter'],
                ['more', '•••', 'Lainnya'],
              ].map(([id, icon, label]) => (
                <button
                  key={id}
                  type="button"
                  className={`studio-editor-tool ${activeStudioMenu === id ? 'active' : ''}`}
                  aria-pressed={activeStudioMenu === id}
                  onClick={() => setActiveStudioMenu(id)}
                >
                  <span className="studio-editor-tool-icon">{icon}</span>
                  <span className="studio-editor-tool-label">{label}</span>
                </button>
              ))}
            </nav>
            {activeStudioMenu === 'filter' && (
              <div className="studio-menu-placeholder">
                Filter visual belum tersedia pada pipeline render saat ini.
              </div>
            )}

"""

marker = "            {/* Studio Render History & Specs Card (under player controls so it won't be empty) */}"
replace_once(marker, toolbar + marker, "toolbar position")

p.write_text(s)
print("PATCH BERHASIL: komponen editor diperbarui.")
