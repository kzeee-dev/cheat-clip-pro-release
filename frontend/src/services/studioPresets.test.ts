import test from 'node:test';
import assert from 'node:assert/strict';
import {
  BUILT_IN_PROFESSIONAL_PRESETS,
  applyPresetConfig,
  getPresetStatus,
  loadCustomPresets,
  saveCustomPreset,
  renameCustomPreset,
  deleteCustomPreset,
} from './studioPresets.ts';

const makeStorage = (initial = '') => {
  let value = initial;
  return {
    getItem: () => value || null,
    setItem: (_key: string, next: string) => { value = next; },
    value: () => value,
  };
};

test('catalog includes five supported built-ins without unsupported grading controls', () => {
  assert.deepEqual(BUILT_IN_PROFESSIONAL_PRESETS.map((preset) => preset.id), [
    'podcast-pro', 'cinematic-pro', 'viral-shorts-pro', 'gaming-pro', 'education-pro',
  ]);
  assert.equal(BUILT_IN_PROFESSIONAL_PRESETS.find((preset) => preset.id === 'podcast-pro')?.config.aspectRatio, '9:16');
  assert.equal(BUILT_IN_PROFESSIONAL_PRESETS.find((preset) => preset.id === 'viral-shorts-pro')?.config.aspectRatio, '9:16');
  assert.equal(BUILT_IN_PROFESSIONAL_PRESETS.find((preset) => preset.id === 'gaming-pro')?.config.streamerPreset, 'pip_corner');
  assert.ok(BUILT_IN_PROFESSIONAL_PRESETS.every((preset) => preset.name && preset.description && preset.visualKey));
  assert.ok(BUILT_IN_PROFESSIONAL_PRESETS.every((preset) => !('colorGrading' in preset.config)));
});

test('preset application merges only its fields into the current render configuration', () => {
  const current = { aspectRatio: '4:3' as const, backgroundStyle: 'black' as const, captionStyle: 'fire_red' as const, originalAudioVolume: 130 };
  const next = applyPresetConfig(current, BUILT_IN_PROFESSIONAL_PRESETS[0].config);
  assert.equal(next.aspectRatio, '9:16');
  assert.equal(next.originalAudioVolume, 130);
  assert.equal(next.captionStyle, 'viral_pop');
});

test('manual edits mark state Custom, restoring the snapshot restores preset status', () => {
  const config = BUILT_IN_PROFESSIONAL_PRESETS[0].config;
  assert.equal(getPresetStatus(config, config), 'active');
  assert.equal(getPresetStatus({ ...config, fontSizePx: 91 }, config), 'custom');
  assert.equal(getPresetStatus({ ...config }, config), 'active');
});

test('custom presets persist, reload, rename, and delete', () => {
  const storage = makeStorage();
  const config = BUILT_IN_PROFESSIONAL_PRESETS[1].config;
  const saved = saveCustomPreset([], 'My Look', config, storage);
  assert.equal(saved.length, 1);
  const loaded = loadCustomPresets(storage);
  assert.equal(loaded[0].name, 'My Look');
  assert.deepEqual(loaded[0].config, config);
  const renamed = renameCustomPreset(loaded, loaded[0].id, 'Night Class', storage);
  assert.equal(renamed[0].name, 'Night Class');
  assert.deepEqual(deleteCustomPreset(renamed, loaded[0].id, storage), []);
});

test('custom preset names are nonempty, unique, and cannot shadow built-ins', () => {
  const storage = makeStorage();
  const config = BUILT_IN_PROFESSIONAL_PRESETS[0].config;
  assert.throws(() => saveCustomPreset([], '   ', config, storage));
  const saved = saveCustomPreset([], 'My Look', config, storage);
  assert.throws(() => saveCustomPreset(saved, 'my look', config, storage));
  assert.throws(() => saveCustomPreset(saved, 'Podcast Pro', config, storage));
  assert.throws(() => renameCustomPreset(saved, saved[0].id, 'Education Pro', storage));
});

test('malformed stored values are ignored and built-in IDs cannot be mutated', () => {
  const broken = makeStorage('{bad json');
  assert.deepEqual(loadCustomPresets(broken), []);
  const storage = makeStorage();
  const builtInId = BUILT_IN_PROFESSIONAL_PRESETS[0].id;
  assert.throws(() => renameCustomPreset([], builtInId, 'New Name', storage));
  assert.throws(() => deleteCustomPreset([], builtInId, storage));
});
