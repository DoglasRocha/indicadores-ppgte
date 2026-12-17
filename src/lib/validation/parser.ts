import Papa from 'papaparse';
import * as XLSX from 'xlsx';
import type {
  DatasetKey,
  DatasetValidationResult,
  DefesaRow,
  DiscenteRow,
  DocenteRow,
  InscricaoRow,
  LoadedDataset
} from '../types';
import { DATASET_SCHEMAS, PPGTE_COURSES, validateHeaders } from './schemas';

type RawRecord = Record<string, unknown>;

function normalizeCellText(value: unknown): string {
  if (value === null || value === undefined) return '';
  return String(value).trim();
}

function normalizeNullableText(value: unknown): string | null {
  const txt = normalizeCellText(value);
  if (!txt || txt.toLowerCase() === 'nan' || txt.toLowerCase() === 'null') {
    return null;
  }
  return txt;
}

function getDataRange(data: XLSX.WorkSheet) {
  const cellNamesWithValues = Object.entries(data)
    .filter(([key, value]) => Boolean(value?.v))
    .map(([key]) => key);

  if (cellNamesWithValues.length === 0) return 'A1:A1'; // evita erro se a planilha estiver vazia

  const cellsWithValues = cellNamesWithValues.map(cell => XLSX.utils.decode_cell(cell));
  const maxRow = Math.max(...cellsWithValues.map(cell => cell.r));
  const maxColumn = Math.max(...cellsWithValues.map(cell => cell.c));
  const lastCellName = XLSX.utils.encode_cell({ c: maxColumn, r: maxRow });

  return `A1:${lastCellName}`;
}

function normalizeCpf(value: unknown): string {
  // Preserva string exatamente como no notebook (.astype(str).str.strip()), removendo sufixo .0 de floats do Excel
  const txt = normalizeCellText(value);
  return txt.endsWith('.0') ? txt.slice(0, -2) : txt;
}

async function parseFileToRawRows(
  file: File,
  acceptedExtensions: string[]
): Promise<{ headers: string[]; rows: RawRecord[] }> {
  const ext = '.' + (file.name.split('.').pop()?.toLowerCase() ?? '');
  if (!acceptedExtensions.includes(ext)) {
    throw new Error(
      `Extensão "${ext || 'desconhecida'}" não suportada. Use: ${acceptedExtensions.join(', ')}.`
    );
  }

  if (ext === '.xlsx' || ext === '.xls') {
    const buffer = await file.arrayBuffer();
    const workbook = XLSX.read(buffer, { type: 'array' });
    const firstSheetName = workbook.SheetNames[0];
    if (!firstSheetName) {
      throw new Error('A planilha Excel não possui nenhuma aba.');
    }
    const sheet = workbook.Sheets[firstSheetName];
    sheet['!ref'] = getDataRange(sheet)
    const matrix = XLSX.utils.sheet_to_json<unknown[]>(sheet, {
      header: 1,
      defval: ''
    });
    if (matrix.length === 0) {
      return { headers: [], rows: [] };
    }
    const headers = (matrix[0] ?? []).map((cell) => normalizeCellText(cell));
    const rows = XLSX.utils.sheet_to_json<RawRecord>(sheet, {
      defval: '',
      raw: false
    });
    // Normaliza chaves dos objetos
    const normalizedRows = rows.map((row) => {
      const clean: RawRecord = {};
      for (const [k, v] of Object.entries(row)) {
        clean[k.trim()] = v;
      }
      return clean;
    });
    return { headers, rows: normalizedRows };
  }

  // CSV via PapaParse com detecção automática de delimitador e remoção de BOM
  const text = await file.text();
  return new Promise((resolve, reject) => {
    Papa.parse<RawRecord>(text, {
      header: true,
      skipEmptyLines: 'greedy',
      transformHeader: (header) => header.replace(/^\uFEFF/, '').trim(),
      complete: (results) => {
        if (results.errors.length > 0 && results.data.length === 0) {
          reject(new Error(`Erro ao interpretar CSV: ${results.errors[0].message}`));
          return;
        }
        const headers = results.meta.fields ?? [];
        resolve({ headers, rows: results.data });
      },
      error: (err: Error) => {
        reject(new Error(`Falha ao ler arquivo CSV: ${err.message}`));
      }
    });
  });
}

function buildInvalidDataset<T>(
  key: DatasetKey,
  fileName: string,
  validation: DatasetValidationResult
): LoadedDataset<T> {
  return {
    key,
    fileName,
    loadedAt: new Date().toISOString(),
    isDemo: false,
    rows: [],
    validation
  };
}

export async function parseAndValidateDataset(
  key: DatasetKey,
  file: File
): Promise<LoadedDataset<InscricaoRow | DiscenteRow | DocenteRow | DefesaRow>> {
  const schema = DATASET_SCHEMAS[key];
  const { headers, rows } = await parseFileToRawRows(file, schema.acceptedExtensions);

  const validation = validateHeaders(key, headers);
  validation.totalRows = rows.length;

  if (!validation.valid) {
    return buildInvalidDataset(key, file.name, validation);
  }

  if (rows.length === 0) {
    validation.valid = false;
    validation.errors.push('O arquivo possui cabeçalhos válidos, mas não contém linhas de dados.');
    return buildInvalidDataset(key, file.name, validation);
  }

  if (key === 'inscricoes') {
    const filtered: InscricaoRow[] = [];
    let invalidYearCount = 0;

    for (const raw of rows) {
      const curso = normalizeCellText(raw['Curso']);
      if (!PPGTE_COURSES.has(curso)) continue;

      const anoNum = Number.parseInt(normalizeCellText(raw['Ano']), 10);
      if (!Number.isFinite(anoNum)) {
        invalidYearCount++;
        continue;
      }

      filtered.push({
        curso,
        ano: anoNum,
        cpf: normalizeCpf(raw['CPF']),
        como_conheceu: normalizeCellText(
          raw['Como teve conhecimento do Curso/Programa desta instituição?']
        ),
        graduacao_obtida_em: normalizeCellText(raw['Graduação obtida em:']),
        renda_mensal_familiar: normalizeCellText(
          raw['Renda total mensal de sua família se situa na faixa de:']
        ),
        tera_necessidade_de_trabalhar: normalizeCellText(
          raw['Você terá necessidade de trabalhar durante o curso?']
        ),
        campus: normalizeCellText(raw['Campus']) || undefined
      });
    }

    validation.filteredRows = filtered.length;
    if (filtered.length === 0) {
      validation.valid = false;
      validation.errors.push(
        'Nenhuma inscrição encontrada para "[246] PPGTE-MESTRADO" ou "[247] PPGTE-DOUTORADO" com ano válido.'
      );
      return buildInvalidDataset(key, file.name, validation);
    }

    if (invalidYearCount > 0) {
      validation.warnings.push(`${invalidYearCount} linha(s) ignorada(s) por ano inválido.`);
    }

    return {
      key,
      fileName: file.name,
      loadedAt: new Date().toISOString(),
      isDemo: false,
      rows: filtered,
      validation
    };
  }

  if (key === 'discentes') {
    const parsed: DiscenteRow[] = rows
      .map((raw) => ({
        CPF: normalizeCpf(raw['CPF']),
        Sexo: normalizeCellText(raw['Sexo']),
        'Local Nascimento': normalizeNullableText(raw['Local Nascimento']),
        'Estado Nascimento': normalizeNullableText(raw['Estado Nascimento']),
        RA: normalizeCellText(raw['RA']) || undefined,
        Curso: normalizeCellText(raw['Curso']) || undefined,
        Matricula: normalizeCellText(raw['Matricula']) || undefined,
        Linha: normalizeCellText(raw['Linha']) || undefined
      }))
      .filter((row) => row.CPF.length > 0);

    validation.filteredRows = parsed.length;
    return {
      key,
      fileName: file.name,
      loadedAt: new Date().toISOString(),
      isDemo: false,
      rows: parsed,
      validation
    };
  }

  if (key === 'docentes') {
    let defaultedYears = 0;
    const parsed: DocenteRow[] = rows
      .map((raw) => {
        const rawYear = normalizeCellText(raw['Ano entrada']);
        const parsedYear = Number.parseInt(rawYear, 10);
        const anoEntrada = Number.isFinite(parsedYear) ? parsedYear : 2021;
        if (!Number.isFinite(parsedYear)) defaultedYears++;
        return {
          Docente: normalizeCellText(raw['Docente']),
          Gênero: normalizeCellText(raw['Gênero']),
          'Ano entrada': anoEntrada
        };
      })
      .filter((row) => row.Docente.length > 0);

    if (defaultedYears > 0) {
      validation.warnings.push(
        `${defaultedYears} docente(s) sem "Ano entrada" receberam o valor padrão 2021 (conforme notebook).`
      );
    }

    validation.filteredRows = parsed.length;
    return {
      key,
      fileName: file.name,
      loadedAt: new Date().toISOString(),
      isDemo: false,
      rows: parsed,
      validation
    };
  }

  // defesas
  const parsed: DefesaRow[] = rows.map((raw) => ({
    participantes_banca: normalizeNullableText(raw['participantes_banca']),
    id_defesa: normalizeCellText(raw['id_defesa']) || undefined,
    nivel: normalizeCellText(raw['nivel']) || undefined,
    aluno: normalizeCellText(raw['aluno']) || undefined,
    titulo: normalizeCellText(raw['titulo']) || undefined
  }));

  const withBanca = parsed.filter((d) => d.participantes_banca !== null).length;
  validation.filteredRows = withBanca;
  if (withBanca === 0) {
    validation.warnings.push('Nenhuma defesa possui texto em "participantes_banca".');
  }

  return {
    key,
    fileName: file.name,
    loadedAt: new Date().toISOString(),
    isDemo: false,
    rows: parsed,
    validation
  };
}
