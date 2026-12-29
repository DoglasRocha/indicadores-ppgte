import type { DefesaRow, MergedDiscenteRow } from '../types';
import type { StackedBreakdown } from './indicators';

export type Nivel = 'mestrado' | 'doutorado';
export type NivelFilter = 'todos' | Nivel;
export type GeneroFilter = 'todos' | 'F' | 'M';

export interface ChartFilters {
  nivel: NivelFilter;
  genero: GeneroFilter;
}

export const DEFAULT_FILTERS: ChartFilters = { nivel: 'todos', genero: 'todos' };

export const NIVEL_OPTIONS: Array<{ value: NivelFilter; label: string }> = [
  { value: 'todos', label: 'Todos' },
  { value: 'mestrado', label: 'Mestrado' },
  { value: 'doutorado', label: 'Doutorado' }
];

export const GENERO_OPTIONS: Array<{ value: GeneroFilter; label: string }> = [
  { value: 'todos', label: 'Todos' },
  { value: 'F', label: 'Mulheres' },
  { value: 'M', label: 'Homens' }
];

export function hasActiveFilters(filters: ChartFilters): boolean {
  return filters.nivel !== 'todos' || filters.genero !== 'todos';
}

export function resolveNivel(text: string | null | undefined): Nivel | null {
  const normalized = (text ?? '').toLowerCase();
  if (normalized.includes('doutorado')) return 'doutorado';
  if (normalized.includes('mestrado')) return 'mestrado';
  return null;
}

export function filterMerged(
  merged: MergedDiscenteRow[],
  filters: ChartFilters
): MergedDiscenteRow[] {
  if (!hasActiveFilters(filters)) return merged;
  return merged.filter(
    (row) =>
      (filters.nivel === 'todos' || resolveNivel(row.curso) === filters.nivel) &&
      (filters.genero === 'todos' || row.Sexo === filters.genero)
  );
}

export function filterDefesas(
  defesas: DefesaRow[],
  nivel: NivelFilter
): { rows: DefesaRow[]; semNivel: number } {
  if (nivel === 'todos') return { rows: defesas, semNivel: 0 };
  const rows: DefesaRow[] = [];
  let semNivel = 0;
  for (const row of defesas) {
    const resolved = resolveNivel(row.nivel);
    if (resolved === nivel) rows.push(row);
    else if (resolved === null) semNivel++;
  }
  return { rows, semNivel };
}

export function buildStableColors(
  base: StackedBreakdown,
  current: StackedBreakdown,
  palette: string[]
): Record<string, string> {
  const colors: Record<string, string> = {};
  base.categories.forEach((cat, idx) => {
    colors[cat.name] = palette[idx % palette.length];
  });
  let next = base.categories.length;
  for (const cat of current.categories) {
    if (!(cat.name in colors)) {
      colors[cat.name] = palette[next % palette.length];
      next++;
    }
  }
  return colors;
}
