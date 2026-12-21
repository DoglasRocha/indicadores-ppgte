export type DatasetKey = 'inscricoes' | 'discentes' | 'docentes' | 'defesas';

export interface InscricaoRow {
  curso: string;
  ano: number;
  cpf: string;
  como_conheceu: string;
  graduacao_obtida_em: string;
  renda_mensal_familiar: string;
  tera_necessidade_de_trabalhar: string;
  campus?: string;
}

export interface DiscenteRow {
  CPF: string;
  Sexo: string;
  'Local Nascimento': string | null;
  'Estado Nascimento': string | null;
  RA?: string;
  Curso?: string;
  Matricula?: string;
  Linha?: string;
}

export interface DocenteRow {
  Docente: string;
  Gênero: string;
  'Ano entrada': number;
}

export interface DefesaRow {
  participantes_banca: string | null;
  id_defesa?: string;
  nivel?: string;
  aluno?: string;
  titulo?: string;
}

export interface DatasetValidationResult {
  valid: boolean;
  foundHeaders: string[];
  missingHeaders: string[];
  extraHeaders: string[];
  totalRows: number;
  filteredRows?: number;
  warnings: string[];
  errors: string[];
}

export interface LoadedDataset<T> {
  key: DatasetKey;
  fileName: string;
  loadedAt: string;
  isDemo: boolean;
  rows: T[];
  validation: DatasetValidationResult;
}

export interface DatasetState {
  inscricoes: LoadedDataset<InscricaoRow> | null;
  discentes: LoadedDataset<DiscenteRow> | null;
  docentes: LoadedDataset<DocenteRow> | null;
  defesas: LoadedDataset<DefesaRow> | null;
}

export interface MergedDiscenteRow extends DiscenteRow, InscricaoRow {
  aprovado: boolean;
  sub_representado: boolean;
}
