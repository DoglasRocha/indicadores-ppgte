import type { DatasetKey, DatasetValidationResult } from '../types';

export interface DatasetSchema {
  key: DatasetKey;
  title: string;
  shortTitle: string;
  expectedFileName: string;
  acceptedExtensions: string[];
  acceptAttr: string;
  description: string;
  requiredHeaders: string[];
  optionalHeaders: string[];
  exampleSnippet: string;
  usedBy: string[];
}

export const DATASET_SCHEMAS: Record<DatasetKey, DatasetSchema> = {
  inscricoes: {
    key: 'inscricoes',
    title: 'Inscrições Totais (PPGTE)',
    shortTitle: 'Inscrições',
    expectedFileName: 'inscricoes_totais.csv',
    acceptedExtensions: ['.csv', '.xlsx', '.xls'],
    acceptAttr: '.csv,.xlsx,.xls',
    description:
      'Base bruta de inscrições da pós-graduação. O painel filtra automaticamente os cursos "[246] PPGTE-MESTRADO" e "[247] PPGTE-DOUTORADO" e cruza pelo CPF com os discentes matriculados.',
    requiredHeaders: [
      'Curso',
      'Ano',
      'CPF',
      'Como teve conhecimento do Curso/Programa desta instituição?',
      'Graduação obtida em:',
      'Renda total mensal de sua família se situa na faixa de:',
      'Você terá necessidade de trabalhar durante o curso?'
    ],
    optionalHeaders: ['Campus'],
    exampleSnippet:
      'Ano,Campus,Curso,CPF,Graduação obtida em:,Como teve conhecimento...,Renda...,Você terá necessidade...',
    usedBy: [
      'IDI Discente (Renda + Sexo)',
      'Breakdown de Renda Familiar',
      'Origem da Graduação',
      'Como Conheceu o PPGTE',
      'Necessidade de Trabalhar'
    ]
  },
  discentes: {
    key: 'discentes',
    title: 'Corpo Discente Anonimizado',
    shortTitle: 'Discentes',
    expectedFileName: 'Corpo discente PPGTE Anonimizado.xlsx',
    acceptedExtensions: ['.xlsx', '.xls', '.csv'],
    acceptAttr: '.xlsx,.xls,.csv',
    description:
      'Planilha do corpo discente do PPGTE (aceita Excel .xlsx/.xls diretamente como no notebook, ou .csv). O campo CPF é usado para parear com os dados socioeconômicos da inscrição.',
    requiredHeaders: ['CPF', 'Sexo', 'Local Nascimento', 'Estado Nascimento'],
    optionalHeaders: [
      'RA',
      'Curso',
      'Nascimento',
      'Matricula',
      'Data ingresso',
      'Data Matricula',
      'Linha',
      'tempo de curso',
      'Custeio',
      'Orientador/a',
      'tempo de titulação'
    ],
    exampleSnippet: 'RA | Curso | CPF | Sexo | Local Nascimento | Estado Nascimento',
    usedBy: [
      'IDI Discente',
      'Proporção de Mulheres',
      'Local e Estado de Nascimento',
      'Mapas Geográficos do Brasil'
    ]
  },
  docentes: {
    key: 'docentes',
    title: 'Corpo Docente PPGTE',
    shortTitle: 'Docentes',
    expectedFileName: 'Docentes PPGTE - Página1.csv',
    acceptedExtensions: ['.csv', '.xlsx', '.xls'],
    acceptAttr: '.csv,.xlsx,.xls',
    description:
      'Relação de docentes do programa com gênero e ano de entrada. Valores ausentes em "Ano entrada" são preenchidos automaticamente como 2021, conforme o notebook.',
    requiredHeaders: ['Docente', 'Gênero', 'Ano entrada'],
    optionalHeaders: [],
    exampleSnippet: 'Docente,Gênero,Ano entrada\nAlex Calazans,M,2023',
    usedBy: ['IDI Docente (Anual e Acumulado)', 'Taxa de Evolução de Diversidade']
  },
  defesas: {
    key: 'defesas',
    title: 'Defesas com Banca',
    shortTitle: 'Defesas e Bancas',
    expectedFileName: 'defesas_com_banca.csv',
    acceptedExtensions: ['.csv', '.xlsx', '.xls'],
    acceptAttr: '.csv,.xlsx,.xls',
    description:
      'Registros de defesas e qualificações com a lista textual dos participantes da banca avaliadora. A análise contabiliza ocorrências de "Profa. Dra." e "Prof. Dr.".',
    requiredHeaders: ['participantes_banca'],
    optionalHeaders: [
      'id_defesa',
      'tipo',
      'nivel',
      'aluno',
      'titulo',
      'quando',
      'onde',
      'contato',
      'qtd_participantes_banca'
    ],
    exampleSnippet: 'id_defesa,tipo,nivel,aluno,participantes_banca',
    usedBy: ['ICDB — Composição de Gênero das Bancas']
  }
};

export const PPGTE_COURSES = new Set(['[246] PPGTE-MESTRADO', '[247] PPGTE-DOUTORADO']);

export function validateHeaders(
  key: DatasetKey,
  rawHeaders: string[]
): DatasetValidationResult {
  const schema = DATASET_SCHEMAS[key];
  const foundHeaders = Array.from(
    new Set(rawHeaders.map((h) => h.trim()).filter((h) => h.length > 0))
  );
  const foundSet = new Set(foundHeaders);
  const knownSet = new Set([...schema.requiredHeaders, ...schema.optionalHeaders]);

  const missingHeaders = schema.requiredHeaders.filter((req) => !foundSet.has(req));
  const extraHeaders = foundHeaders.filter((h) => !knownSet.has(h));

  const errors: string[] = [];
  const warnings: string[] = [];

  if (foundHeaders.length === 0) {
    errors.push('Nenhum cabeçalho foi encontrado na primeira linha do arquivo.');
  }

  if (missingHeaders.length > 0) {
    errors.push(
      `Cabeçalhos obrigatórios ausentes (${missingHeaders.length}): ${missingHeaders.join(', ')}.`
    );
  }

  if (extraHeaders.length > 0) {
    warnings.push(
      `Colunas adicionais ignoradas (${extraHeaders.length}): ${extraHeaders.slice(0, 5).join(', ')}${extraHeaders.length > 5 ? '...' : ''}.`
    );
  }

  return {
    valid: errors.length === 0,
    foundHeaders,
    missingHeaders,
    extraHeaders,
    totalRows: 0,
    warnings,
    errors
  };
}
