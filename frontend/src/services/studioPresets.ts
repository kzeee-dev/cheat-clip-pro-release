import type { ProfessionalPresetConfig } from '../types';

export interface ProfessionalPreset {
  id: string;
  name: string;
  description: string;
  config: ProfessionalPresetConfig;
  visualKey: 'portrait-dynamic' | 'landscape-minimal' | 'portrait-bold' | 'gameplay-pip' | 'landscape-clean';
}

export interface CustomProfessionalPreset {
  id: string;
  name: string;
  config: ProfessionalPresetConfig;
  createdAt: number;
  updatedAt: number;
}

export interface PresetStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export const CUSTOM_PRESETS_STORAGE_KEY = 'cheat_clip_professional_presets_v1';

export const BUILT_IN_PROFESSIONAL_PRESETS: readonly ProfessionalPreset[] = Object.freeze([
  {
    id: 'podcast-pro', name: 'Podcast Pro',
    description: 'Portrait framing with active speaker tracking and dynamic word captions.',
    visualKey: 'portrait-dynamic',
    config: Object.freeze({ aspectRatio: '9:16', backgroundStyle: 'blurred', enableFaceTracking: true, streamerPreset: 'none', captionStyle: 'viral_pop', captionFont: 'Outfit', fontSize: 'big', fontSizePx: 82, textCase: 'uppercase', subtitlePositionMode: 'bottom', subtitleYPercent: 21, subtitleOffsetSeconds: 0 }),
  },
  {
    id: 'cinematic-pro', name: 'Cinematic Pro',
    description: 'Landscape composition with restrained, clean subtitles and a supported background treatment.',
    visualKey: 'landscape-minimal',
    config: Object.freeze({ aspectRatio: '16:9_landscape', backgroundStyle: 'black', enableFaceTracking: false, streamerPreset: 'none', captionStyle: 'clean_minimal', captionFont: 'Inter', fontSize: 'medium', fontSizePx: 54, textCase: 'capitalize', subtitlePositionMode: 'bottom', subtitleYPercent: 10, subtitleOffsetSeconds: 0 }),
  },
  {
    id: 'viral-shorts-pro', name: 'Viral Shorts Pro',
    description: 'Vertical short-form layout with bold captions and automatic subject framing.',
    visualKey: 'portrait-bold',
    config: Object.freeze({ aspectRatio: '9:16', backgroundStyle: 'blurred', enableFaceTracking: true, streamerPreset: 'none', captionStyle: 'beast_punch', captionFont: 'Anton', fontSize: 'big', fontSizePx: 96, textCase: 'uppercase', subtitlePositionMode: 'bottom', subtitleYPercent: 23, subtitleOffsetSeconds: 0 }),
  },
  {
    id: 'gaming-pro', name: 'Gaming Pro',
    description: 'Gameplay with supported corner picture-in-picture facecam and high-contrast captions.',
    visualKey: 'gameplay-pip',
    config: Object.freeze({ aspectRatio: '9:16', backgroundStyle: 'black', enableFaceTracking: false, streamerPreset: 'pip_corner', facecamPosition: 'top_right', captionStyle: 'electric_cyan', captionFont: 'Anton', fontSize: 'big', fontSizePx: 84, textCase: 'uppercase', subtitlePositionMode: 'bottom', subtitleYPercent: 20, subtitleOffsetSeconds: 0 }),
  },
  {
    id: 'education-pro', name: 'Education Pro',
    description: 'Clean landscape captions with comfortable size and a professional, uncluttered layout.',
    visualKey: 'landscape-clean',
    config: Object.freeze({ aspectRatio: '16:9_landscape', backgroundStyle: 'black', enableFaceTracking: false, streamerPreset: 'none', captionStyle: 'clean_minimal', captionFont: 'Inter', fontSize: 'medium', fontSizePx: 58, textCase: 'capitalize', subtitlePositionMode: 'bottom', subtitleYPercent: 10, subtitleOffsetSeconds: 0 }),
  },
]);

const BUILT_IN_IDS = new Set(BUILT_IN_PROFESSIONAL_PRESETS.map(({ id }) => id));
const ALLOWED_CONFIG_KEYS = new Set([
  'aspectRatio', 'backgroundStyle', 'enableFaceTracking', 'streamerPreset', 'facecamPosition',
  'captionStyle', 'captionFont', 'fontSize', 'fontSizePx', 'textCase', 'subtitlePositionMode',
  'subtitleYPercent', 'subtitleCenterYPercent', 'subtitleOffsetSeconds',
]);

function normalizeName(name: string): string {
  return name.trim().replace(/\s+/g, ' ');
}

function assertAvailableName(name: string, presets: CustomProfessionalPreset[], exceptId?: string): string {
  const normalized = normalizeName(name);
  if (!normalized) throw new Error('Preset name cannot be empty.');
  const key = normalized.toLocaleLowerCase();
  if (BUILT_IN_PROFESSIONAL_PRESETS.some((preset) => preset.name.toLocaleLowerCase() === key)) {
    throw new Error('Built-in preset names are reserved.');
  }
  if (presets.some((preset) => preset.id !== exceptId && preset.name.toLocaleLowerCase() === key)) {
    throw new Error('A preset with this name already exists.');
  }
  return normalized;
}

function validConfig(value: unknown): value is ProfessionalPresetConfig {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
  const entries = Object.entries(value as Record<string, unknown>);
  return entries.every(([key, item]) => ALLOWED_CONFIG_KEYS.has(key) && item !== undefined);
}

export function loadCustomPresets(storage?: PresetStorage): CustomProfessionalPreset[] {
  try {
    const raw = (storage ?? (typeof localStorage === 'undefined' ? undefined : localStorage))?.getItem(CUSTOM_PRESETS_STORAGE_KEY);
    if (!raw) return [];
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.filter((item): item is CustomProfessionalPreset => Boolean(
      item && typeof item === 'object' && typeof item.id === 'string' && !BUILT_IN_IDS.has(item.id)
      && typeof item.name === 'string' && item.name.trim() && validConfig(item.config)
      && Number.isFinite(item.createdAt) && Number.isFinite(item.updatedAt)
    ));
  } catch {
    return [];
  }
}

function persist(presets: CustomProfessionalPreset[], storage?: PresetStorage): void {
  (storage ?? (typeof localStorage === 'undefined' ? undefined : localStorage))?.setItem(CUSTOM_PRESETS_STORAGE_KEY, JSON.stringify(presets));
}

export function saveCustomPreset(
  presets: CustomProfessionalPreset[], name: string, config: ProfessionalPresetConfig, storage?: PresetStorage,
): CustomProfessionalPreset[] {
  if (!validConfig(config)) throw new Error('Preset configuration contains unsupported fields.');
  const now = Date.now();
  const preset: CustomProfessionalPreset = {
    id: `custom-${now.toString(36)}-${Math.random().toString(36).slice(2, 8)}`,
    name: assertAvailableName(name, presets), config: { ...config }, createdAt: now, updatedAt: now,
  };
  const next = [...presets, preset];
  persist(next, storage);
  return next;
}

export function renameCustomPreset(
  presets: CustomProfessionalPreset[], id: string, name: string, storage?: PresetStorage,
): CustomProfessionalPreset[] {
  if (BUILT_IN_IDS.has(id)) throw new Error('Built-in presets cannot be renamed.');
  const existing = presets.find((preset) => preset.id === id);
  if (!existing) throw new Error('Custom preset was not found.');
  const renamed = { ...existing, name: assertAvailableName(name, presets, id), updatedAt: Date.now() };
  const next = presets.map((preset) => preset.id === id ? renamed : preset);
  persist(next, storage);
  return next;
}

export function deleteCustomPreset(
  presets: CustomProfessionalPreset[], id: string, storage?: PresetStorage,
): CustomProfessionalPreset[] {
  if (BUILT_IN_IDS.has(id)) throw new Error('Built-in presets cannot be deleted.');
  if (!presets.some((preset) => preset.id === id)) throw new Error('Custom preset was not found.');
  const next = presets.filter((preset) => preset.id !== id);
  persist(next, storage);
  return next;
}

export function applyPresetConfig<T extends object>(current: T, config: ProfessionalPresetConfig): T & ProfessionalPresetConfig {
  return { ...current, ...config };
}

export function getPresetStatus(current: ProfessionalPresetConfig, applied: ProfessionalPresetConfig): 'active' | 'custom' {
  const keys = Object.keys(applied) as (keyof ProfessionalPresetConfig)[];
  return keys.every((key) => current[key] === applied[key]) ? 'active' : 'custom';
}
