import { describe, expect, it } from 'vitest';
import {
  DEFAULT_FILTERS,
  buildStableColors,
  filterDefesas,
  filterMerged,
  resolveNivel
} from './filters';
import { computeStackedBreakdown, mergeDiscentesInscricoes } from './indicators';
import { buildDemoDatasets } from '../data/demoData';
import type { DefesaRow } from '../types';

describe('filtros dos gráficos', () => {
  const demo = buildDemoDatasets();
  const merged = mergeDiscentesInscricoes(demo.discentes!.rows, demo.inscricoes!.rows);

  it('identifica o nível a partir do texto do curso ou da defesa', () => {
    expect(resolveNivel('[246] PPGTE-MESTRADO')).toBe('mestrado');
    expect(resolveNivel('[247] PPGTE-DOUTORADO')).toBe('doutorado');
    expect(resolveNivel('Doutorado/Qualificação')).toBe('doutorado');
    expect(resolveNivel('Qualificação')).toBeNull();
    expect(resolveNivel(undefined)).toBeNull();
  });

  it('mantém todos os registros sem filtro', () => {
    expect(filterMerged(merged, DEFAULT_FILTERS)).toBe(merged);
  });

  it('particiona os ingressantes por nível e por gênero e combina os dois', () => {
    const mestrado = filterMerged(merged, { nivel: 'mestrado', genero: 'todos' });
    const doutorado = filterMerged(merged, { nivel: 'doutorado', genero: 'todos' });
    expect(mestrado.length).toBeGreaterThan(0);
    expect(doutorado.length).toBeGreaterThan(0);
    expect(mestrado.length + doutorado.length).toBe(merged.length);

    const doutorandas = filterMerged(merged, { nivel: 'doutorado', genero: 'F' });
    const doutorandos = filterMerged(merged, { nivel: 'doutorado', genero: 'M' });
    expect(doutorandas.every((r) => r.Sexo === 'F' && r.curso.includes('DOUTORADO'))).toBe(true);
    expect(doutorandas.length + doutorandos.length).toBe(doutorado.length);
  });

  it('exclui registros sem gênero informado apenas quando há filtro de gênero', () => {
    const rows = [{ ...merged[0], Sexo: '' }];
    expect(filterMerged(rows, DEFAULT_FILTERS)).toHaveLength(1);
    expect(filterMerged(rows, { nivel: 'todos', genero: 'F' })).toHaveLength(0);
    expect(filterMerged(rows, { nivel: 'todos', genero: 'M' })).toHaveLength(0);
  });

  it('filtra defesas por nível e conta as que não informam o nível', () => {
    const defesas: DefesaRow[] = [
      { participantes_banca: 'a', nivel: 'Mestrado' },
      { participantes_banca: 'b', nivel: 'Doutorado/Qualificação' },
      { participantes_banca: 'c' }
    ];
    expect(filterDefesas(defesas, 'todos')).toEqual({ rows: defesas, semNivel: 0 });
    expect(filterDefesas(defesas, 'doutorado')).toEqual({ rows: [defesas[1]], semNivel: 1 });
  });

  it('preserva a cor das categorias quando o filtro elimina alguma', () => {
    const palette = ['#1', '#2', '#3', '#4'];
    const rows = ['A', 'B', 'C'].map((como_conheceu) => ({ ...merged[0], como_conheceu }));
    const base = computeStackedBreakdown(rows, (r) => r.como_conheceu);
    const current = computeStackedBreakdown(
      [rows[1], { ...merged[0], como_conheceu: 'D' }],
      (r) => r.como_conheceu
    );
    const colors = buildStableColors(base, current, palette);
    expect(colors.B).toBe('#2');
    expect(colors.D).toBe('#4');
  });
});
