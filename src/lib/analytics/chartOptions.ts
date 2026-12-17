import type { EChartsCoreOption } from 'echarts';
import type {
  AnnualCumulativePoint,
  DiversityGrowthPoint,
  GeoDistributionResult,
  IcdbResult,
  IdiPoint,
  StackedBreakdown
} from './indicators';

const DEFAULT_TOOLBOX = {
  right: 12,
  top: 4,
  feature: {
    saveAsImage: {
      title: 'Baixar gráfico',
      pixelRatio: 2
    }
  }
};

export const PPGTE_PALETTE = [
  '#005DB7',
  '#FFBE00',
  '#1B9E77',
  '#7570B3',
  '#D95F02',
  '#E7298A',
  '#003063',
  '#66A61E',
  '#A6761D',
  '#64748B'
];

export function buildIdiChartOption(points: IdiPoint[]): EChartsCoreOption {
  const years = points.map((p) => String(p.ano));
  return {
    tooltip: {
      trigger: 'axis',
      valueFormatter: (val: unknown) =>
        typeof val === 'number' ? `${val.toFixed(1)}%` : 'Sem dados'
    },
    legend: {
      bottom: 0,
      type: 'scroll'
    },
    toolbox: DEFAULT_TOOLBOX,
    grid: { left: 52, right: 24, top: 44, bottom: 56 },
    xAxis: {
      type: 'category',
      data: years,
      name: 'Ano',
      nameLocation: 'middle',
      nameGap: 24
    },
    yAxis: {
      type: 'value',
      name: 'IDI (%)',
      min: 0,
      max: 110,
      axisLabel: { formatter: '{value}%' }
    },
    series: [
      {
        name: 'IDI Discente (Novos Ingressantes)',
        type: 'line',
        data: points.map((p) => Number(p.idiDiscente.toFixed(1))),
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 3, color: '#005DB7' },
        itemStyle: { color: '#005DB7' },
        label: { show: true, position: 'top', formatter: '{c}%', fontSize: 11 }
      },
      {
        name: 'IDI Discente (Acumulado)',
        type: 'line',
        data: points.map((p) => Number(p.idiDiscenteAcumulado.toFixed(1))),
        symbol: 'rect',
        symbolSize: 8,
        lineStyle: { width: 3, type: 'dashed', color: '#1B9E77' },
        itemStyle: { color: '#1B9E77' }
      },
      {
        name: 'IDI Docente (Novos Ingressantes)',
        type: 'line',
        connectNulls: false,
        data: points.map((p) => (p.idiDocente !== null ? Number(p.idiDocente.toFixed(1)) : null)),
        symbol: 'triangle',
        symbolSize: 9,
        lineStyle: { width: 3, type: 'dotted', color: '#D95F02' },
        itemStyle: { color: '#D95F02' }
      },
      {
        name: 'IDI Docente (Acumulado)',
        type: 'line',
        connectNulls: true,
        data: points.map((p) =>
          p.idiDocenteAcumulado !== null ? Number(p.idiDocenteAcumulado.toFixed(1)) : null
        ),
        symbol: 'diamond',
        symbolSize: 9,
        lineStyle: { width: 2.5, color: '#001C3A' },
        itemStyle: { color: '#001C3A' }
      }
    ]
  };
}

export function buildAnnualCumulativeOption(
  points: AnnualCumulativePoint[],
  config: {
    barLabel: string;
    trendLabel: string;
    cumLabel: string;
    barColor: string;
    lineColor: string;
    cumColor: string;
    yAxisLabel: string;
  }
): EChartsCoreOption {
  const years = points.map((p) => String(p.ano));
  return {
    tooltip: {
      trigger: 'axis',
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [];
        if (list.length === 0) return '';
        const idx = list[0].dataIndex as number;
        const p = points[idx];
        return `
          <div style="font-size:12px;line-height:1.5">
            <strong>Ano ${p.ano}</strong><br/>
            Anual: <strong>${p.targetCount}/${p.total} (${p.pctAnual.toFixed(1)}%)</strong><br/>
            Acumulado: <strong>${p.targetAcumulado}/${p.totalAcumulado} (${p.pctAcumulado.toFixed(1)}%)</strong>
          </div>
        `;
      }
    },
    legend: { bottom: 0, type: 'scroll' },
    toolbox: DEFAULT_TOOLBOX,
    grid: { left: 52, right: 24, top: 44, bottom: 56 },
    xAxis: { type: 'category', data: years },
    yAxis: {
      type: 'value',
      name: config.yAxisLabel,
      min: 0,
      max: 105,
      axisLabel: { formatter: '{value}%' }
    },
    series: [
      {
        name: config.barLabel,
        type: 'bar',
        barMaxWidth: 48,
        data: points.map((p) => Number(p.pctAnual.toFixed(1))),
        itemStyle: { color: config.barColor, opacity: 0.45, borderRadius: [6, 6, 0, 0] },
        label: {
          show: true,
          position: 'top',
          formatter: (params: { dataIndex: number }) => {
            const pt = points[params.dataIndex];
            return `${pt.targetCount}/${pt.total}\n(${pt.pctAnual.toFixed(1)}%)`;
          },
          fontSize: 11,
          color: '#0D1117'
        }
      },
      {
        name: config.trendLabel,
        type: 'line',
        data: points.map((p) => Number(p.pctAnual.toFixed(1))),
        symbol: 'circle',
        symbolSize: 8,
        lineStyle: { width: 2.5, color: config.lineColor },
        itemStyle: { color: config.lineColor }
      },
      {
        name: config.cumLabel,
        type: 'line',
        data: points.map((p) => Number(p.pctAcumulado.toFixed(1))),
        symbol: 'rect',
        symbolSize: 8,
        lineStyle: { width: 2.5, type: 'dashed', color: config.cumColor },
        itemStyle: { color: config.cumColor },
        label: {
          show: true,
          position: 'bottom',
          formatter: '{c}%',
          fontSize: 11,
          color: config.cumColor
        }
      }
    ]
  };
}

export function buildStackedPercentOption(
  breakdown: StackedBreakdown,
  colorOverrides?: Record<string, string>
): EChartsCoreOption {
  const years = breakdown.anos.map(String);
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params: unknown) => {
        const list = Array.isArray(params) ? params : [];
        if (list.length === 0) return '';
        const yearIdx = list[0].dataIndex as number;
        const lines = [`<strong>Ano ${years[yearIdx]}</strong>`];
        for (const item of list) {
          const cat = breakdown.categories[item.seriesIndex as number];
          const abs = cat?.absByYear[yearIdx] ?? 0;
          const pct = cat?.pctByYear[yearIdx] ?? 0;
          if (abs > 0) {
            lines.push(
              `${item.marker} ${cat.name}: <strong>${abs}</strong> (${pct.toFixed(1)}%)`
            );
          }
        }
        return `<div style="font-size:12px;line-height:1.5">${lines.join('<br/>')}</div>`;
      }
    },
    legend: {
      bottom: 0,
      type: 'scroll'
    },
    toolbox: DEFAULT_TOOLBOX,
    grid: { left: 52, right: 20, top: 36, bottom: 68 },
    xAxis: { type: 'category', data: years },
    yAxis: {
      type: 'value',
      name: 'Ingressantes (%)',
      min: 0,
      max: 100,
      axisLabel: { formatter: '{value}%' }
    },
    series: breakdown.categories.map((cat, idx) => {
      const color = colorOverrides?.[cat.name] ?? PPGTE_PALETTE[idx % PPGTE_PALETTE.length];
      return {
        name: cat.highlighted ? `${cat.name} *` : cat.name,
        type: 'bar',
        stack: 'total',
        barMaxWidth: 56,
        data: cat.pctByYear.map((v) => Number(v.toFixed(2))),
        itemStyle: {
          color,
          borderColor: cat.highlighted ? '#0D1117' : '#FFFFFF',
          borderWidth: cat.highlighted ? 2 : 0.75
        },
        label: {
          show: true,
          position: 'inside',
          fontSize: 10,
          color: '#FFFFFF',
          formatter: (params: { dataIndex: number; value: number }) => {
            if (params.value <= 6) return '';
            const abs = cat.absByYear[params.dataIndex] ?? 0;
            return `${abs} (${params.value.toFixed(1)}%)`;
          }
        }
      };
    })
  };
}

export function buildDiversityEvolutionOption(
  points: DiversityGrowthPoint[]
): EChartsCoreOption {
  const years = points.map((p) => String(p.ano));
  return {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      valueFormatter: (val: unknown) =>
        typeof val === 'number' ? `${val >= 0 ? '+' : ''}${val.toFixed(1)}%` : 'Sem base'
    },
    legend: { bottom: 0 },
    toolbox: DEFAULT_TOOLBOX,
    grid: { left: 56, right: 24, top: 40, bottom: 52 },
    xAxis: { type: 'category', data: years },
    yAxis: {
      type: 'value',
      name: 'Variação Anual (%)',
      axisLabel: { formatter: '{value}%' }
    },
    series: [
      {
        name: 'Discentes',
        type: 'bar',
        barMaxWidth: 34,
        data: points.map((p) => (p.discentes !== null ? Number(p.discentes.toFixed(1)) : null)),
        itemStyle: { color: '#005DB7', borderRadius: 4 },
        label: {
          show: true,
          position: 'top',
          formatter: (p: { value: number | null }) =>
            p.value !== null ? `${p.value >= 0 ? '+' : ''}${p.value}%` : '',
          fontSize: 11
        }
      },
      {
        name: 'Docentes',
        type: 'bar',
        barMaxWidth: 34,
        data: points.map((p) => (p.docentes !== null ? Number(p.docentes.toFixed(1)) : null)),
        itemStyle: { color: '#D95F02', borderRadius: 4 },
        label: {
          show: true,
          position: 'top',
          formatter: (p: { value: number | null }) =>
            p.value !== null ? `${p.value >= 0 ? '+' : ''}${p.value}%` : '',
          fontSize: 11
        },
        markLine: {
          silent: true,
          symbol: 'none',
          lineStyle: { color: '#0D1117', width: 1.5 },
          data: [{ yAxis: 0 }]
        }
      }
    ]
  };
}

export function buildIcdbOption(icdb: IcdbResult): EChartsCoreOption {
  const colorByCategory: Record<string, string> = {
    'Bancas com Mulheres': '#005DB7',
    'Bancas Exclusivas de Mulheres': '#1B9E77',
    'Bancas Exclusivas de Homens': '#D95F02'
  };

  return {
    tooltip: {
      trigger: 'item',
      formatter: '{b}: <strong>{c}</strong> bancas ({d}%)'
    },
    legend: {
      bottom: 0,
      type: 'scroll'
    },
    toolbox: DEFAULT_TOOLBOX,
    series: [
      {
        name: 'Composição das Bancas',
        type: 'pie',
        radius: ['42%', '72%'],
        center: ['50%', '45%'],
        itemStyle: {
          borderRadius: 6,
          borderColor: '#FFFFFF',
          borderWidth: 2
        },
        label: {
          formatter: '{b}\n{c} ({d}%)',
          fontSize: 11
        },
        data: icdb.categorias.map((c) => ({
          name: c.name,
          value: c.value,
          itemStyle: { color: colorByCategory[c.name] ?? '#64748B' }
        }))
      }
    ]
  };
}

export function buildBrazilMapOption(
  geo: GeoDistributionResult,
  config: { titleLabel: string; color: string; scaleFactor: number }
): EChartsCoreOption {
  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: unknown) => {
        const p = params as { name: string; value?: [number, number, number] };
        const count = p.value?.[2] ?? 0;
        return `<strong>${p.name}</strong><br/>${config.titleLabel}: <strong>${count}</strong>`;
      }
    },
    toolbox: DEFAULT_TOOLBOX,
    geo: {
      map: 'brazil',
      roam: true,
      zoom: 1.15,
      center: [-52, -15],
      itemStyle: {
        areaColor: '#F6F6F6',
        borderColor: '#C1C1C1',
        borderWidth: 1
      },
      emphasis: {
        itemStyle: {
          areaColor: '#FFF8DF'
        },
        label: {
          show: false
        }
      }
    },
    series: [
      {
        name: config.titleLabel,
        type: 'scatter',
        coordinateSystem: 'geo',
        data: geo.points.map((pt) => ({
          name: pt.name,
          value: [pt.lon, pt.lat, pt.count]
        })),
        symbolSize: (val: number[]) => {
          const count = val[2] ?? 1;
          return Math.max(10, Math.min(48, Math.sqrt(count) * config.scaleFactor));
        },
        itemStyle: {
          color: config.color,
          opacity: 0.8,
          borderColor: '#001C3A',
          borderWidth: 1.5
        },
        label: {
          show: true,
          position: 'right',
          formatter: (params: { name: string; value: number[] }) => {
            const count = params.value[2] ?? 0;
            return count >= 3 || params.name === 'Manaus' ? `${params.name} (${count})` : '';
          },
          fontSize: 10,
          fontWeight: 600,
          color: '#0D1117'
        }
      }
    ]
  };
}
