/**
 * Static class maps for the small tinted icon tiles used on the dashboard,
 * daily planner, progress and profile screens.
 *
 * These tiles used to be coloured with inline `style={{ backgroundColor:
 * var(--vata-100) }}` — but no `--vata-100` / `--ayurveda-600` variable has
 * ever existed, so the browser dropped the declaration and the tiles rendered
 * transparent with the icon inheriting whatever text colour was around them.
 *
 * The maps are written out as complete class names (never concatenated) so
 * Tailwind can see them at build time, and every entry carries its own
 * `dark:` partner so the tiles re-theme with the rest of the app.
 */
export type TileColor = 'ayurveda' | 'sage' | 'vata' | 'pitta' | 'kapha';

const TILE_BG: Record<string, string> = {
  ayurveda: 'bg-ayurveda-100',
  sage: 'bg-sage-100',
  vata: 'bg-dosha-vata/15',
  pitta: 'bg-dosha-pitta/15',
  kapha: 'bg-dosha-kapha/15',
};

const TILE_INK: Record<string, string> = {
  ayurveda: 'text-ayurveda-700 dark:text-ayurveda-300',
  sage: 'text-sage-700 dark:text-sage-400',
  vata: 'text-dosha-vata',
  pitta: 'text-dosha-pitta',
  kapha: 'text-dosha-kapha',
};

/** Background class for a tinted tile; unknown keys fall back to sage. */
export function tileBg(color: string): string {
  return TILE_BG[color] ?? TILE_BG.sage;
}

/** Foreground class for the icon inside a tinted tile. */
export function tileInk(color: string): string {
  return TILE_INK[color] ?? TILE_INK.sage;
}
