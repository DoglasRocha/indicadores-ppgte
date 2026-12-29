<script lang="ts">
  import { AlertTriangle } from '@lucide/svelte';
  import type { DefesaRow, DocenteRow, MergedDiscenteRow } from '../types';
  import {
    FAIXAS_BAIXA_RENDA,
    computeAnnualCumulativeSeries,
    computeDiversityEvolution,
    computeIcdb,
    computeIdiSeries,
    computeStackedBreakdown
  } from '../analytics/indicators';
  import {
    buildAnnualCumulativeOption,
    buildDiversityEvolutionOption,
    buildIcdbOption,
    buildIdiChartOption,
    buildStackedPercentOption
  } from '../analytics/chartOptions';
  import { filterDefesas, filterMerged, type ChartFilters } from '../analytics/filters';
  import ChartCard from '../components/ChartCard.svelte';
  import EChart from '../components/EChart.svelte';

  interface Props {
    merged: MergedDiscenteRow[];
    filters: ChartFilters;
    docentes: DocenteRow[];
    defesas: DefesaRow[];
    onGoToUpload: () => void;
  }

  let { merged, filters, docentes, defesas, onGoToUpload }: Props = $props();

  const RENDA_COLORS: Record<string, string> = {
    'Até um salário mínimo': '#D95F02',
    'De um a dois salários mínimos': '#7570B3',
    'De três a quatro salários mínimos': '#1B9E77',
    'De cinco a dez salários mínimos': '#E7298A',
    'De onze a quinze salários mínimos': '#66A61E',
    'De desesseis a vinte salários mínimos': '#E6AB02',
    'Mais de vinte salários-mínimos': '#A6761D'
  };

  const RENDA_ORDER = Object.keys(RENDA_COLORS);

  const filtered = $derived(filterMerged(merged, filters));
  const filteredByNivel = $derived(filterMerged(merged, { nivel: filters.nivel, genero: 'todos' }));
  const filteredDefesas = $derived(filterDefesas(defesas, filters.nivel));

  const idiNote = $derived.by(() => {
    const parts: string[] = [];
    if (filters.genero === 'F') {
      parts.push(
        'Com o filtro Mulheres, o IDI discente é sempre 100%, pois toda mulher é contada como grupo sub-representado.'
      );
    } else if (filters.genero === 'M') {
      parts.push('Com o filtro Homens, o IDI discente reflete apenas a renda familiar até 2 SM.');
    }
    if (docentes.length > 0 && (filters.genero !== 'todos' || filters.nivel !== 'todos')) {
      parts.push('Os filtros não se aplicam aos docentes.');
    }
    return parts.join(' ');
  });
  const mulheresNote = $derived(
    filters.genero === 'todos'
      ? ''
      : 'O filtro de gênero não se aplica a este gráfico, que já mede a proporção de mulheres.'
  );
  const icdbNote = $derived.by(() => {
    const parts: string[] = [];
    if (filters.genero !== 'todos') {
      parts.push(
        'O filtro de gênero não se aplica a este gráfico: a base de defesas não informa o gênero de quem defende.'
      );
    }
    if (filteredDefesas.semNivel > 0) {
      parts.push(
        `${filteredDefesas.semNivel} defesa(s) sem mestrado ou doutorado na coluna "nivel" ficaram de fora.`
      );
    }
    return parts.join(' ');
  });

  const idiPoints = $derived(computeIdiSeries(filtered, docentes));
  const mulheresPoints = $derived(
    computeAnnualCumulativeSeries(filteredByNivel, (r) => r.Sexo === 'F')
  );
  const rendaStacked = $derived(
    computeStackedBreakdown(filtered, (r) => r.renda_mensal_familiar, {
      highlightCategories: FAIXAS_BAIXA_RENDA,
      orderedCategories: RENDA_ORDER
    })
  );
  const baixaRendaPoints = $derived(
    computeAnnualCumulativeSeries(filtered, (r) =>
      FAIXAS_BAIXA_RENDA.has(r.renda_mensal_familiar)
    )
  );
  const diversityEvolution = $derived(computeDiversityEvolution(filtered, docentes));
  const icdb = $derived(computeIcdb(filteredDefesas.rows));

  const idiOption = $derived(buildIdiChartOption(idiPoints));
  const mulheresOption = $derived(
    buildAnnualCumulativeOption(mulheresPoints, {
      barLabel: '% Mulheres (Anual)',
      trendLabel: 'Tendência Anual (%)',
      cumLabel: '% Mulheres (Acumulado)',
      barColor: '#7570B3',
      lineColor: '#5B21B6',
      cumColor: '#1B9E77',
      yAxisLabel: 'Mulheres (%)'
    })
  );
  const rendaStackedOption = $derived(buildStackedPercentOption(rendaStacked, RENDA_COLORS));
  const baixaRendaOption = $derived(
    buildAnnualCumulativeOption(baixaRendaPoints, {
      barLabel: '% Renda até 2 SM (Anual)',
      trendLabel: 'Tendência Anual (%)',
      cumLabel: '% Renda até 2 SM (Acumulado)',
      barColor: '#1B9E77',
      lineColor: '#0F766E',
      cumColor: '#D95F02',
      yAxisLabel: 'Representatividade (%)'
    })
  );
  const evolutionOption = $derived(buildDiversityEvolutionOption(diversityEvolution));
  const icdbOption = $derived(buildIcdbOption(icdb));
</script>

<div class="space-y-6">
  {#if merged.length === 0 && defesas.length === 0}
    <div class="flex flex-col items-start justify-between gap-3 rounded-xl border border-[#FFBE00] bg-[#FFF8DF] p-5 sm:flex-row sm:items-center">
      <div class="flex items-start gap-3">
        <AlertTriangle class="mt-0.5 h-5 w-5 shrink-0 text-[#003063]" aria-hidden="true" />
        <div>
          <h2 class="font-display text-sm font-bold text-[#0D1117]">
            Nenhum dado carregado para os indicadores
          </h2>
          <p class="mt-0.5 text-xs text-[#475569]">
            Faça o upload das planilhas na aba <strong>Visão Geral & Upload</strong> ou clique em <strong>Carregar dados de demonstração</strong> no cabeçalho.
          </p>
        </div>
      </div>
      <button
        type="button"
        onclick={onGoToUpload}
        class="rounded-lg bg-[#005DB7] px-3.5 py-2 font-display text-xs font-semibold text-white transition hover:bg-[#00468C]"
      >
        Ir para Upload
      </button>
    </div>
  {:else}
    <!-- IDI: Discentes vs Docentes -->
    {#if merged.length > 0 && filtered.length === 0}
      <div class="rounded-xl border border-[#DFE2EB] bg-white p-5 text-sm text-[#475569]">
        Nenhum ingressante corresponde aos filtros selecionados.
      </div>
    {:else if merged.length > 0}
      <ChartCard
        title="Evolução do Indicador de Diversidade e Inclusão (IDI) — Discentes vs. Docentes"
        subtitle="Percentual de representatividade de grupos sub-representados (Sexo F ou renda familiar até 2 SM para discentes; Gênero F para docentes)"
        badge="Indicador IDI"
        tipId="tip-idi"
        tipTitle="Cálculo do IDI"
        note={idiNote}
        tipDescription="Discentes: proporção anual e acumulada de ingressantes com Sexo = 'F' ou renda familiar mensal até 2 salários mínimos. Docentes: proporção anual e acumulada de docentes com Gênero = 'F'; em anos sem novas entradas docentes, repete-se o valor do ano anterior."
      >
        <EChart option={idiOption} height="400px" ariaLabel="Gráfico de evolução do IDI discente e docente" />
      </ChartCard>

      <!-- Mulheres Ingressantes + Taxa de Evolução -->
      <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <ChartCard
          title="Proporção de Mulheres Ingressantes (Anual vs. Acumulado)"
          subtitle="Recorte de gênero feminino no corpo discente pareado do PPGTE"
          badge="Breakdown IDI"
          note={mulheresNote}
        >
          <EChart option={mulheresOption} height="360px" ariaLabel="Proporção de mulheres ingressantes por ano" />
        </ChartCard>

        <ChartCard
          title="Taxa de Evolução de Diversidade (Crescimento Ano a Ano)"
          subtitle="Variação percentual anual do IDI entre discentes e docentes ingressantes"
          badge="Evolução Anual"
          tipId="tip-evolucao"
          tipTitle="Crescimento Ano a Ano"
          note={idiNote}
          tipDescription="Calcula a variação percentual (pct_change × 100) do IDI anual de cada grupo em relação ao ano imediatamente anterior com registro."
        >
          {#if diversityEvolution.length > 0}
            <EChart option={evolutionOption} height="360px" ariaLabel="Taxa de evolução percentual do IDI" />
          {:else}
            <p class="py-12 text-center text-sm text-[#7A7A7A]">
              São necessários pelo menos dois anos distintos para calcular a variação ano a ano.
            </p>
          {/if}
        </ChartCard>
      </div>

      <!-- Painel Renda Familiar -->
      <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <ChartCard
          title="Distribuição Completa de Renda Familiar Mensal"
          subtitle="Faixas de até 2 Salários Mínimos (*) destacadas com borda escura"
          badge="Renda Familiar"
        >
          <EChart option={rendaStackedOption} height="410px" ariaLabel="Distribuição percentual da renda familiar por ano" />
        </ChartCard>

        <ChartCard
          title="Evolução Isolada do Grupo de Menor Renda (Até 2 SM)"
          subtitle="Representatividade anual versus acumulada de ingressantes com renda familiar até 2 salários mínimos"
          badge="Recorte Baixa Renda"
        >
          <EChart option={baixaRendaOption} height="410px" ariaLabel="Evolução do grupo de renda até 2 salários mínimos" />
        </ChartCard>
      </div>
    {:else}
      <div class="rounded-xl border border-[#DFE2EB] bg-white p-5 text-sm text-[#475569]">
        Para exibir os gráficos do <strong>IDI</strong>, <strong>Mulheres</strong>, <strong>Renda</strong> e <strong>Taxa de Evolução</strong>, carregue <strong>Inscrições Totais</strong> e <strong>Corpo Discente</strong>.
      </div>
    {/if}

    <!-- ICDB -->
    {#if defesas.length > 0}
      <ChartCard
        title="Indicador de Composição Diversificada de Bancas (ICDB)"
        subtitle="Classificação de gênero das bancas avaliadoras com base nos títulos 'Profa. Dra.' e 'Prof. Dr.'"
        badge="Indicador ICDB"
        tipId="tip-icdb"
        tipTitle="Classificação ICDB"
        note={icdbNote}
        tipDescription="Analisa registros com 'participantes_banca' preenchido, exclui registros indefinidos (sem os termos 'Profa. Dra.' ou 'Prof. Dr.') e calcula a participação feminina em bancas exclusivas ou mistas."
      >
        <div class="grid grid-cols-1 items-center gap-6 lg:grid-cols-3">
          <div class="lg:col-span-2">
            {#if icdb.totalValidas > 0}
              <EChart option={icdbOption} height="360px" ariaLabel="Composição de gênero das bancas de defesa" />
            {:else}
              <p class="py-12 text-center text-sm text-[#7A7A7A]">
                Nenhuma banca válida com os padrões "Profa. Dra." ou "Prof. Dr." foi identificada{filters.nivel === 'todos' ? '' : ` para ${filters.nivel}`}.
              </p>
            {/if}
          </div>

          <div class="space-y-3">
            <div class="rounded-lg border border-[#DFE2EB] bg-[#FAFDFD] p-4">
              <p class="text-xs font-medium text-[#475569]">Bancas analisadas (gênero identificado)</p>
              <p class="mt-1 font-display text-2xl font-bold text-[#0D1117]">
                {icdb.totalValidas}
              </p>
              {#if icdb.indefinidas > 0}
                <p class="mt-0.5 text-[11px] text-[#7A7A7A]">
                  {icdb.indefinidas} registro(s) indefinido(s) excluído(s)
                </p>
              {/if}
            </div>

            <div class="rounded-lg border border-[#DFE2EB] bg-[#FAFDFD] p-4">
              <p class="text-xs font-medium text-[#475569]">Bancas com participação de mulheres</p>
              <p class="mt-1 font-display text-2xl font-bold text-[#005DB7]">
                {icdb.bancasComMulheres}
              </p>
            </div>

            <div class="rounded-lg border border-[#FFBE00] bg-[#FFF8DF] p-4">
              <p class="text-xs font-semibold text-[#003063]">
                Taxa absoluta de bancas com mulheres
              </p>
              <p class="mt-1 font-display text-3xl font-extrabold text-[#0D1117]">
                {icdb.taxaMulheres.toFixed(2)}%
              </p>
              <p class="mt-0.5 text-[11px] text-[#475569]">Exclusivas + mistas sobre o total válido</p>
            </div>
          </div>
        </div>
      </ChartCard>
    {:else}
      <div class="rounded-xl border border-[#DFE2EB] bg-white p-5 text-sm text-[#475569]">
        Carregue o arquivo <strong>Defesas com Banca</strong> na aba de upload para visualizar o <strong>ICDB</strong>.
      </div>
    {/if}
  {/if}
</div>
