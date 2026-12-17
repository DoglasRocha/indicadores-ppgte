import { describe, expect, it } from 'vitest';
import {
  computeDiversityEvolution,
  computeGeoDistribution,
  computeIcdb,
  computeIdiSeries,
  computeStackedBreakdown,
  mergeDiscentesInscricoes
} from './indicators';
import type { DefesaRow, DiscenteRow, DocenteRow, InscricaoRow } from '../types';

describe('PPGTE analytical indicators', () => {
  const inscricoes: InscricaoRow[] = [
    {
      curso: '[246] PPGTE-MESTRADO',
      ano: 2021,
      cpf: '111',
      como_conheceu: 'Internet',
      graduacao_obtida_em: 'Universidade pública federal',
      renda_mensal_familiar: 'Até um salário mínimo',
      tera_necessidade_de_trabalhar: 'Sim'
    },
    {
      curso: '[247] PPGTE-DOUTORADO',
      ano: 2021,
      cpf: '222',
      como_conheceu: 'Internet',
      graduacao_obtida_em: 'Universidade particular',
      renda_mensal_familiar: 'De cinco a dez salários mínimos',
      tera_necessidade_de_trabalhar: 'Não'
    },
    {
      curso: '[246] PPGTE-MESTRADO',
      ano: 2022,
      cpf: '333',
      como_conheceu: 'Por informações de alunos ou ex-alunos da UTFPR',
      graduacao_obtida_em: 'Universidade pública municipal/estadual',
      renda_mensal_familiar: 'De cinco a dez salários mínimos',
      tera_necessidade_de_trabalhar: 'Sim'
    }
  ];

  const discentes: DiscenteRow[] = [
    { CPF: '111', Sexo: 'M', 'Local Nascimento': 'Curitiba', 'Estado Nascimento': 'Paraná' },
    { CPF: '222', Sexo: 'M', 'Local Nascimento': 'Curitiba', 'Estado Nascimento': 'Paraná' },
    { CPF: '333', Sexo: 'F', 'Local Nascimento': null, 'Estado Nascimento': null }
  ];

  const docentes: DocenteRow[] = [
    { Docente: 'Prof A', Gênero: 'F', 'Ano entrada': 2021 },
    { Docente: 'Prof B', Gênero: 'M', 'Ano entrada': 2021 }
  ];

  it('computes IDI annual, cumulative and docente ffill accurately', () => {
    const merged = mergeDiscentesInscricoes(discentes, inscricoes);
    expect(merged.length).toBe(3);

    const idi = computeIdiSeries(merged, docentes);
    expect(idi).toHaveLength(2);

    // 2021: 111 é sub_representado (renda até 1 SM), 222 não -> 50%
    expect(idi[0].ano).toBe(2021);
    expect(idi[0].idiDiscente).toBeCloseTo(50, 5);
    expect(idi[0].idiDiscenteAcumulado).toBeCloseTo(50, 5);
    expect(idi[0].idiDocente).toBeCloseTo(50, 5);
    expect(idi[0].idiDocenteAcumulado).toBeCloseTo(50, 5);

    // 2022: 333 é F -> 100% anual; acumulado 2/3 = 66.6667%; sem docentes em 2022, repete o ano anterior (50%)
    expect(idi[1].ano).toBe(2022);
    expect(idi[1].idiDiscente).toBeCloseTo(100, 5);
    expect(idi[1].idiDiscenteAcumulado).toBeCloseTo(66.6667, 2);
    expect(idi[1].idiDocente).toBeCloseTo(50, 5);
    expect(idi[1].idiDocenteAcumulado).toBeCloseTo(50, 5);
  });

  it('computes year-over-year diversity growth', () => {
    const merged = mergeDiscentesInscricoes(discentes, inscricoes);
    const growth = computeDiversityEvolution(merged, docentes);
    expect(growth).toEqual([{ ano: 2022, discentes: 100, docentes: null }]);
  });

  it('classifies ICDB defesas excluding indefinidas', () => {
    const defesas: DefesaRow[] = [
      { participantes_banca: 'Profa. Dra. Ana, Profa. Dra. Maria' },
      { participantes_banca: 'Profa. Dra. Ana, Prof. Dr. João' },
      { participantes_banca: 'Prof. Dr. João, Prof. Dr. Pedro' },
      { participantes_banca: 'Sem titulação padrão' },
      { participantes_banca: null }
    ];

    const icdb = computeIcdb(defesas);
    expect(icdb.totalValidas).toBe(3);
    expect(icdb.bancasComMulheres).toBe(2);
    expect(icdb.indefinidas).toBe(1);
    expect(icdb.taxaMulheres).toBeCloseTo(66.6667, 2);
  });

  it('groups top-N and null values in stacked breakdown and maps geo points', () => {
    const merged = mergeDiscentesInscricoes(discentes, inscricoes);
    const cityStack = computeStackedBreakdown(merged, (r) => r['Local Nascimento'], { topN: 1 });
    expect(cityStack.categories.map((c) => c.name)).toContain('Curitiba');
    expect(cityStack.categories.map((c) => c.name)).toContain('Não informado');

    const geo = computeGeoDistribution(merged, 'city');
    expect(geo.points).toHaveLength(1);
    expect(geo.points[0].name).toBe('Curitiba');
    expect(geo.points[0].count).toBe(2);
  });
});
