const fs = require('fs');
const ts = require('typescript');

const file = 'src/components/ClipStudioSection.tsx';
let source = fs.readFileSync(file, 'utf8');

if (source.includes('openStudioSections')) {
  throw new Error('State accordion sudah ada. Dihentikan agar tidak menggandakan patch.');
}

const labels = {
  'group-canvas': 'Format & Latar Video',
  'group-facecam': 'Layout Streamer & Facecam',
  'group-title-banner': 'Teks Judul / Hook',
  'group-subtitles': 'Subtitle & Sinkronisasi',
  'group-bgm': 'Musik Latar',
  'group-sfx': 'Sound Effect Hook',
  'group-audio-boost': 'Boost Volume Audio Asli',
  'group-watermark': 'Watermark Video',
  'group-filename': 'Opsi Nama Berkas',
  'group-batch-titles': 'Judul Klip Terpilih',
  'group-export-mode': 'Mode Ekspor',
  'group-checklist': 'Checklist Render Batch',
  'group-hw': 'Akselerasi Hardware & Render',
};

const sf = ts.createSourceFile(file, source, ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
const edits = [];
const found = new Set();

function classText(opening) {
  const attr = opening.attributes.properties.find(p =>
    p.name && p.name.getText(sf) === 'className'
  );
  return attr?.initializer?.getText(sf) || '';
}

function visit(node) {
  if (ts.isJsxElement(node)) {
    const opening = node.openingElement;
    const group = Object.keys(labels).find(k => classText(opening).includes(k));

    if (opening.tagName.getText(sf) === 'div' && group) {
      if (found.has(group)) throw new Error(`Duplikat: ${group}`);

      const header = node.children.find(child =>
        ts.isJsxElement(child) &&
        child.openingElement.tagName.getText(sf) === 'div' &&
        classText(child.openingElement).includes('group-header')
      );

      if (!header || !node.closingElement) {
        throw new Error(`Header/penutup tidak ditemukan: ${group}`);
      }

      found.add(group);
      const key = group.replace('group-', '');

      const toggle = `
              <button
                type="button"
                className={\`studio-accordion-toggle \${openStudioSections['${key}'] ? 'is-open' : ''}\`}
                aria-label="${labels[group]}"
                aria-expanded={openStudioSections['${key}']}
                onClick={() => setOpenStudioSections(prev => ({ ...prev, ['${key}']: !prev['${key}'] }))}
              >
                <span aria-hidden="true">⌄</span>
              </button>
`;

      edits.push(
        { pos: header.closingElement.getStart(sf), text: toggle },
        { pos: header.end, text: `\n            <div className="studio-accordion-content" style={{ display: openStudioSections['${key}'] ? 'block' : 'none' }}>\n` },
        { pos: node.closingElement.getStart(sf), text: '\n            </div>\n' }
      );
    }
  }
  ts.forEachChild(node, visit);
}

visit(sf);

if (found.size !== 13) {
  throw new Error(`Ditemukan ${found.size}/13 kelompok. File tidak diubah.`);
}

edits.sort((a, b) => b.pos - a.pos);
for (const e of edits) {
  source = source.slice(0, e.pos) + e.text + source.slice(e.pos);
}

const anchor = '  const { t } = useLanguage();';
const state = `
  const [openStudioSections, setOpenStudioSections] = useState<Record<string, boolean>>({
    canvas: true,
    facecam: false,
    'title-banner': false,
    subtitles: false,
    bgm: false,
    sfx: false,
    'audio-boost': false,
    watermark: false,
    filename: false,
    'batch-titles': false,
    'export-mode': false,
    checklist: false,
    hw: false,
  });
`;

if (!source.includes(anchor)) throw new Error('Anchor state tidak ditemukan.');
source = source.replace(anchor, anchor + state);

fs.writeFileSync(file, source);
console.log(`Berhasil memasang accordion pada ${found.size} kelompok.`);
