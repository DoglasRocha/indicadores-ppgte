import type {
  DefesaRow,
  DiscenteRow,
  DocenteRow,
  InscricaoRow,
  MergedDiscenteRow
} from '../types';

export const FAIXAS_BAIXA_RENDA = new Set([
  'Até um salário mínimo',
  'De um a dois salários mínimos'
]);

export const UNIVERSIDADES_PUBLICAS = new Set([
  'Universidade pública federal',
  'Universidade pública municipal/estadual'
]);

export interface IdiPoint {
  ano: number;
  idiDiscente: number;
  idiDiscenteAcumulado: number;
  idiDocente: number | null;
  idiDocenteAcumulado: number | null;
}

export interface AnnualCumulativePoint {
  ano: number;
  total: number;
  targetCount: number;
  pctAnual: number;
  totalAcumulado: number;
  targetAcumulado: number;
  pctAcumulado: number;
}

export interface StackedSeriesItem {
  name: string;
  pctByYear: number[];
  absByYear: number[];
  highlighted: boolean;
}

export interface StackedBreakdown {
  anos: number[];
  categories: StackedSeriesItem[];
}

export interface DiversityGrowthPoint {
  ano: number;
  discentes: number | null;
  docentes: number | null;
}

export interface IcdbResult {
  totalValidas: number;
  bancasComMulheres: number;
  taxaMulheres: number;
  indefinidas: number;
  categorias: Array<{
    name: 'Bancas Exclusivas de Mulheres' | 'Bancas com Mulheres' | 'Bancas Exclusivas de Homens';
    value: number;
  }>;
}

export interface GeoPoint {
  name: string;
  lat: number;
  lon: number;
  count: number;
}

export interface GeoDistributionResult {
  points: GeoPoint[];
  unmapped: Array<{ name: string; count: number }>;
  totalMappedRecords: number;
}

const CITY_COORDINATES: Record<string, [number, number]> = {
  curitiba: [-25.4284, -49.2733],
  'são josé dos pinhais': [-25.5348, -49.1916],
  'ponta grossa': [-25.095, -50.1619],
  guarapuava: [-25.3951, -51.458],
  araucária: [-25.5915, -49.4101],
  'siqueira campos': [-23.6888, -49.8335],
  pinhais: [-25.4419, -49.1919],
  piraquara: [-25.4423, -49.0632],
  colombo: [-25.2917, -49.2242],
  'campo largo': [-25.4578, -49.5222],
  cascavel: [-24.9578, -53.459],
  londrina: [-23.3103, -51.1628],
  maringá: [-23.421, -51.9331],
  toledo: [-24.7145, -53.7431],
  'foz do iguaçu': [-25.5477, -54.5828],
  paranaguá: [-25.5204, -48.5089],
  castro: [-24.7925, -50.0119],
  lapa: [-25.7725, -49.7153],
  joinville: [-26.3045, -48.8434],
  florianópolis: [-27.5954, -48.548],
  'porto alegre': [-30.0346, -51.2177],
  'são paulo': [-23.5505, -46.6333],
  'rio de janeiro': [-22.9068, -43.1729],
  'belo horizonte': [-19.9167, -43.9345],
  brasília: [-15.7801, -47.9292],
  manaus: [-3.119, -60.0217]
};

const STATE_COORDINATES: Record<string, [number, number]> = {
  paraná: [-24.8, -51.5],
  'são paulo': [-22.5, -48.5],
  'santa catarina': [-27.2, -50.5],
  'rio grande do sul': [-30.0, -53.5],
  'rio de janeiro': [-22.3, -42.5],
  'minas gerais': [-18.5, -44.5],
  'distrito federal': [-15.78, -47.93],
  bahia: [-12.5, -41.5],
  amazonas: [-3.0, -63.0]
};

function normalizeLookupKey(text: string): string {
  return text.trim().toLowerCase();
}

export function mergeDiscentesInscricoes(
  discentes: DiscenteRow[],
  inscricoes: InscricaoRow[]
): MergedDiscenteRow[] {
  const inscricoesByCpf = new Map<string, InscricaoRow[]>();
  for (const insc of inscricoes) {
    const key = insc.cpf.trim();
    if (!key) continue;
    const list = inscricoesByCpf.get(key) ?? [];
    list.push(insc);
    inscricoesByCpf.set(key, list);
  }

  const merged: MergedDiscenteRow[] = [];
  for (const disc of discentes) {
    const matches = inscricoesByCpf.get(disc.CPF.trim());
    if (!matches) continue;
    for (const insc of matches) {
      const subRepresentado =
        disc.Sexo === 'F' || FAIXAS_BAIXA_RENDA.has(insc.renda_mensal_familiar);
      merged.push({
        ...disc,
        ...insc,
        aprovado: true,
        sub_representado: subRepresentado
      });
    }
  }
  return merged;
}

export function computeIdiSeries(
  merged: MergedDiscenteRow[],
  docentes: DocenteRow[]
): IdiPoint[] {
  if (merged.length === 0) return [];

  const anosDiscentes = Array.from(new Set(merged.map((r) => r.ano))).sort((a, b) => a - b);

  // Docentes por ano de entrada
  const anosDocentes = Array.from(new Set(docentes.map((d) => d['Ano entrada']))).sort(
    (a, b) => a - b
  );
  const docenteStatsByYear = new Map<number, { annual: number; cumulative: number }>();

  for (const ano of anosDocentes) {
    const exactYear = docentes.filter((d) => d['Ano entrada'] === ano);
    const upToYear = docentes.filter((d) => d['Ano entrada'] <= ano);
    const annual =
      exactYear.length > 0
        ? (exactYear.filter((d) => d.Gênero === 'F').length / exactYear.length) * 100
        : 0;
    const cumulative =
      upToYear.length > 0
        ? (upToYear.filter((d) => d.Gênero === 'F').length / upToYear.length) * 100
        : 0;
    docenteStatsByYear.set(ano, { annual, cumulative });
  }

  let lastDocenteAnnual: number | null = null;
  let lastDocenteAccumulated: number | null = null;

  // Caso existam docentes cadastrados antes do primeiro ano discente, inicializa o último valor conhecido
  const firstDiscenteYear = anosDiscentes[0];
  for (const anoDoc of anosDocentes) {
    if (anoDoc < firstDiscenteYear) {
      const priorStat = docenteStatsByYear.get(anoDoc);
      if (priorStat) {
        lastDocenteAnnual = priorStat.annual;
        lastDocenteAccumulated = priorStat.cumulative;
      }
    }
  }

  return anosDiscentes.map((ano) => {
    const exactRows = merged.filter((r) => r.ano === ano);
    const upToRows = merged.filter((r) => r.ano <= ano);

    const idiDiscente =
      exactRows.length > 0
        ? (exactRows.filter((r) => r.sub_representado).length / exactRows.length) * 100
        : 0;

    const idiDiscenteAcumulado =
      upToRows.length > 0
        ? (upToRows.filter((r) => r.sub_representado).length / upToRows.length) * 100
        : 0;

    const docStat = docenteStatsByYear.get(ano);
    if (docStat) {
      lastDocenteAnnual = docStat.annual;
      lastDocenteAccumulated = docStat.cumulative;
    }

    return {
      ano,
      idiDiscente,
      idiDiscenteAcumulado,
      idiDocente: lastDocenteAnnual,
      idiDocenteAcumulado: lastDocenteAccumulated
    };
  });
}

export function computeAnnualCumulativeSeries(
  merged: MergedDiscenteRow[],
  predicate: (row: MergedDiscenteRow) => boolean
): AnnualCumulativePoint[] {
  if (merged.length === 0) return [];
  const anos = Array.from(new Set(merged.map((r) => r.ano))).sort((a, b) => a - b);

  let totalAcumulado = 0;
  let targetAcumulado = 0;

  return anos.map((ano) => {
    const rows = merged.filter((r) => r.ano === ano);
    const total = rows.length;
    const targetCount = rows.filter(predicate).length;

    totalAcumulado += total;
    targetAcumulado += targetCount;

    return {
      ano,
      total,
      targetCount,
      pctAnual: total > 0 ? (targetCount / total) * 100 : 0,
      totalAcumulado,
      targetAcumulado,
      pctAcumulado: totalAcumulado > 0 ? (targetAcumulado / totalAcumulado) * 100 : 0
    };
  });
}

export function computeDiversityEvolution(
  merged: MergedDiscenteRow[],
  docentes: DocenteRow[]
): DiversityGrowthPoint[] {
  const anosDiscentes = Array.from(new Set(merged.map((r) => r.ano))).sort((a, b) => a - b);
  const discenteAnnual = anosDiscentes.map((ano) => {
    const rows = merged.filter((r) => r.ano === ano);
    return {
      ano,
      val: rows.length > 0 ? (rows.filter((r) => r.sub_representado).length / rows.length) * 100 : 0
    };
  });

  const anosDocentes = Array.from(new Set(docentes.map((d) => d['Ano entrada']))).sort(
    (a, b) => a - b
  );
  const docenteAnnual = anosDocentes.map((ano) => {
    const rows = docentes.filter((d) => d['Ano entrada'] === ano);
    return {
      ano,
      val: rows.length > 0 ? (rows.filter((d) => d.Gênero === 'F').length / rows.length) * 100 : 0
    };
  });

  const growthDiscenteByYear = new Map<number, number>();
  for (let i = 1; i < discenteAnnual.length; i++) {
    const prev = discenteAnnual[i - 1].val;
    const curr = discenteAnnual[i].val;
    if (prev !== 0) {
      growthDiscenteByYear.set(discenteAnnual[i].ano, ((curr - prev) / prev) * 100);
    }
  }

  const growthDocenteByYear = new Map<number, number>();
  for (let i = 1; i < docenteAnnual.length; i++) {
    const prev = docenteAnnual[i - 1].val;
    const curr = docenteAnnual[i].val;
    if (prev !== 0) {
      growthDocenteByYear.set(docenteAnnual[i].ano, ((curr - prev) / prev) * 100);
    }
  }

  const allYears = Array.from(
    new Set([...growthDiscenteByYear.keys(), ...growthDocenteByYear.keys()])
  ).sort((a, b) => a - b);

  return allYears.map((ano) => ({
    ano,
    discentes: growthDiscenteByYear.get(ano) ?? null,
    docentes: growthDocenteByYear.get(ano) ?? null
  }));
}

export function computeIcdb(defesas: DefesaRow[]): IcdbResult {
  let exclusivasMulheres = 0;
  let comMulheres = 0;
  let exclusivasHomens = 0;
  let indefinidas = 0;

  for (const row of defesas) {
    const texto = row.participantes_banca;
    if (!texto || typeof texto !== 'string' || texto.trim().length === 0) continue;

    const mulheres = texto.split('Profa. Dra.').length - 1;
    const homens = texto.split('Prof. Dr.').length - 1;

    if (mulheres > 0 && homens === 0) {
      exclusivasMulheres++;
    } else if (mulheres > 0 && homens > 0) {
      comMulheres++;
    } else if (homens > 0 && mulheres === 0) {
      exclusivasHomens++;
    } else {
      indefinidas++;
    }
  }

  const totalValidas = exclusivasMulheres + comMulheres + exclusivasHomens;
  const bancasComMulheres = exclusivasMulheres + comMulheres;
  const taxaMulheres = totalValidas > 0 ? (bancasComMulheres / totalValidas) * 100 : 0;

  return {
    totalValidas,
    bancasComMulheres,
    taxaMulheres,
    indefinidas,
    categorias: [
      { name: 'Bancas com Mulheres', value: comMulheres },
      { name: 'Bancas Exclusivas de Mulheres', value: exclusivasMulheres },
      { name: 'Bancas Exclusivas de Homens', value: exclusivasHomens }
    ].filter((item) => item.value > 0) as IcdbResult['categorias']
  };
}

export function computeStackedBreakdown(
  merged: MergedDiscenteRow[],
  getCategory: (row: MergedDiscenteRow) => string | null | undefined,
  options?: {
    topN?: number;
    highlightCategories?: Set<string>;
    orderedCategories?: string[];
  }
): StackedBreakdown {
  if (merged.length === 0) {
    return { anos: [], categories: [] };
  }

  const anos = Array.from(new Set(merged.map((r) => r.ano))).sort((a, b) => a - b);

  // Se topN estiver definido, determina categorias mais frequentes (excluindo nulos)
  let allowedTop: Set<string> | null = null;
  if (options?.topN) {
    const counts = new Map<string, number>();
    for (const row of merged) {
      const val = getCategory(row)?.trim();
      if (!val) continue;
      counts.set(val, (counts.get(val) ?? 0) + 1);
    }
    const topList = Array.from(counts.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, options.topN)
      .map(([name]) => name);
    allowedTop = new Set(topList);
  }

  const resolveLabel = (row: MergedDiscenteRow): string => {
    const raw = getCategory(row)?.trim();
    if (!raw) return 'Não informado';
    if (allowedTop && !allowedTop.has(raw)) return 'Outros';
    return raw;
  };

  const categorySet = new Set<string>();
  const countsByYear = new Map<number, Map<string, number>>();
  const totalsByYear = new Map<number, number>();

  for (const ano of anos) {
    countsByYear.set(ano, new Map());
    totalsByYear.set(ano, 0);
  }

  for (const row of merged) {
    const cat = resolveLabel(row);
    categorySet.add(cat);
    const yrMap = countsByYear.get(row.ano)!;
    yrMap.set(cat, (yrMap.get(cat) ?? 0) + 1);
    totalsByYear.set(row.ano, (totalsByYear.get(row.ano) ?? 0) + 1);
  }

  let ordered = Array.from(categorySet).sort((a, b) => a.localeCompare(b, 'pt-BR'));
  if (options?.orderedCategories) {
    const preferred = options.orderedCategories.filter((c) => categorySet.has(c));
    const remaining = ordered.filter((c) => !preferred.includes(c));
    ordered = [...preferred, ...remaining];
  }

  const categories: StackedSeriesItem[] = ordered.map((name) => {
    const absByYear = anos.map((ano) => countsByYear.get(ano)?.get(name) ?? 0);
    const pctByYear = anos.map((ano, idx) => {
      const total = totalsByYear.get(ano) ?? 0;
      return total > 0 ? (absByYear[idx] / total) * 100 : 0;
    });
    return {
      name,
      absByYear,
      pctByYear,
      highlighted: options?.highlightCategories?.has(name) ?? false
    };
  });

  return { anos, categories };
}

export function computeGeoDistribution(
  merged: MergedDiscenteRow[],
  mode: 'city' | 'state'
): GeoDistributionResult {
  const dict = mode === 'city' ? CITY_COORDINATES : STATE_COORDINATES;
  const counts = new Map<string, { displayName: string; count: number }>();

  for (const row of merged) {
    const raw = mode === 'city' ? row['Local Nascimento'] : row['Estado Nascimento'];
    if (!raw || !raw.trim()) continue;
    const key = normalizeLookupKey(raw);
    const existing = counts.get(key);
    if (existing) {
      existing.count++;
    } else {
      counts.set(key, { displayName: raw.trim(), count: 1 });
    }
  }

  const points: GeoPoint[] = [];
  const unmapped: Array<{ name: string; count: number }> = [];
  let totalMappedRecords = 0;

  for (const [key, entry] of counts.entries()) {
    const coords = dict[key];
    if (coords) {
      points.push({
        name: entry.displayName,
        lat: coords[0],
        lon: coords[1],
        count: entry.count
      });
      totalMappedRecords += entry.count;
    } else {
      unmapped.push({ name: entry.displayName, count: entry.count });
    }
  }

  points.sort((a, b) => b.count - a.count);
  unmapped.sort((a, b) => b.count - a.count);

  return { points, unmapped, totalMappedRecords };
}
