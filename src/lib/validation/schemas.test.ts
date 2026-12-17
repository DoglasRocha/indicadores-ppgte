import { describe, expect, it } from 'vitest';
import { validateHeaders } from './schemas';
import { parseAndValidateDataset } from './parser';

describe('validateHeaders', () => {
  it('accepts valid headers with extra optional/unknown columns', () => {
    const result = validateHeaders('docentes', [' Docente ', 'Gênero', 'Ano entrada', 'Observacao']);
    expect(result.valid).toBe(true);
    expect(result.missingHeaders).toEqual([]);
    expect(result.extraHeaders).toEqual(['Observacao']);
    expect(result.warnings.length).toBe(1);
  });

  it('rejects missing required headers and reports exact missing names', () => {
    const result = validateHeaders('inscricoes', ['Curso', 'Ano', 'CPF']);
    expect(result.valid).toBe(false);
    expect(result.missingHeaders).toContain('Graduação obtida em:');
    expect(result.missingHeaders).toContain(
      'Renda total mensal de sua família se situa na faixa de:'
    );
    expect(result.errors.length).toBeGreaterThan(0);
  });

  it('rejects empty header list', () => {
    const result = validateHeaders('defesas', []);
    expect(result.valid).toBe(false);
    expect(result.missingHeaders).toEqual(['participantes_banca']);
  });
});

describe('parseAndValidateDataset', () => {
  it('filters PPGTE courses and handles semicolon CSV', async () => {
    const csv = [
      'Curso;Ano;CPF;Como teve conhecimento do Curso/Programa desta instituição?;Graduação obtida em:;Renda total mensal de sua família se situa na faixa de:;Você terá necessidade de trabalhar durante o curso?',
      '[246] PPGTE-MESTRADO;2023;12345678900;Internet;Universidade pública federal;Até um salário mínimo;Sim',
      '[999] OUTRO-CURSO;2023;99999999999;Internet;Universidade particular;Mais de vinte salários-mínimos;Não'
    ].join('\n');

    const file = new File([csv], 'inscricoes_totais.csv', { type: 'text/csv' });
    const parsed = await parseAndValidateDataset('inscricoes', file);

    expect(parsed.validation.valid).toBe(true);
    expect(parsed.validation.totalRows).toBe(2);
    expect(parsed.validation.filteredRows).toBe(1);
    expect(parsed.rows.length).toBe(1);
  });

  it('rejects CSV when no PPGTE course rows exist', async () => {
    const csv = [
      'Curso,Ano,CPF,Como teve conhecimento do Curso/Programa desta instituição?,Graduação obtida em:,Renda total mensal de sua família se situa na faixa de:,Você terá necessidade de trabalhar durante o curso?',
      '[100] OUTRO,2023,123,Internet,Outros,Até um salário mínimo,Sim'
    ].join('\n');

    const file = new File([csv], 'inscricoes.csv', { type: 'text/csv' });
    const parsed = await parseAndValidateDataset('inscricoes', file);

    expect(parsed.validation.valid).toBe(false);
    expect(parsed.validation.errors[0]).toContain('Nenhuma inscrição encontrada');
  });
});
