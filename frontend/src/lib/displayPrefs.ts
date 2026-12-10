/**
 * Display preferences (Settings → Appearance) that have to reach the whole
 * document, not just the control that changed:
 *
 *   · compact_mode       → `html[data-compact]` (slightly denser rem scale)
 *   · animations_enabled → `html[data-motion]`
 *   · reduced_motion     → `html[data-motion]` (accessibility)
 *
 * The server copy lives in /api/users/me/preferences; a localStorage mirror
 * is kept so the effect is correct on the very first paint, before (or
 * without) a successful request.
 */

type DisplayPrefs = {
  compact_mode?: boolean;
  animations_enabled?: boolean;
  reduced_motion?: boolean;
};

const STORAGE_KEY = 'ayucare.display-prefs';

function readCache(): DisplayPrefs {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as DisplayPrefs) : {};
  } catch {
    return {};
  }
}

let cached: DisplayPrefs = typeof localStorage === 'undefined' ? {} : readCache();

/** Write the flags onto <html> so the CSS rules in index.css can react. */
export function applyDisplayPrefs(next: DisplayPrefs): void {
  for (const key of ['compact_mode', 'animations_enabled', 'reduced_motion'] as const) {
    if (typeof next[key] === 'boolean') cached = { ...cached, [key]: next[key] };
  }
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(cached));
  } catch {
    /* private mode — the in-memory copy still applies for this session */
  }
  if (typeof document === 'undefined') return;

  const root = document.documentElement;
  const motionOff = cached.reduced_motion === true || cached.animations_enabled === false;
  root.dataset.motion = motionOff ? 'off' : 'on';
  root.dataset.compact = cached.compact_mode ? 'true' : 'false';
}

/**
 * Apply the cached copy immediately, then refresh it from the account.
 * Safe to call more than once; fails quietly when signed out or offline.
 */
export async function loadDisplayPreferences(): Promise<void> {
  applyDisplayPrefs(cached);

  const token = localStorage.getItem('access_token');
  if (!token) return;
  try {
    const res = await fetch('/api/users/me/preferences', {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const data = await res.json().catch(() => null);
    const p = data?.preferences;
    if (!p) return;
    applyDisplayPrefs({
      compact_mode: p.compact_mode,
      animations_enabled: p.animations_enabled,
      reduced_motion: p.reduced_motion,
    });
  } catch {
    /* offline: the cached copy is already in effect */
  }
}
