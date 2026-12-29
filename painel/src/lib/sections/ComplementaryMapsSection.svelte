<script lang="ts">
  import { onMount } from 'svelte';
  import * as echarts from 'echarts';
  import { AlertTriangle, MapPin } from '@lucide/svelte';
  import brazilGeoUrl from '../../assets/brazil-states.geojson?url';
  import type { MergedDiscenteRow } from '../types';
  import {
    UNIVERSIDADES_PUBLICAS,
    computeAnnualCumulativeSeries,
    computeGeoDistribution,
    computeStackedBreakdown
  } from '../analytics/indicators';
  import { buildStableColors, filterMerged, type ChartFilters } from '../analytics/filters';
  import {
    PPGTE_PALETTE,
    buildAnnualCumulativeOption,
    buildBrazilMapOption,
    buildStackedPercentOption
  } from '../analytics/chartOptions';
  import ChartCard from '../components/ChartCard.svelte';
  import EChart from '../components/EChart.svelte';

  interface Props {
    merged: MergedDiscenteRow[];
    filters: ChartFilters;
    onGoToUpload: () => void;
  }

  let { merged, filters, onGoToUpload }: Props = $props();

  let mapReady = $state(Boolean(echarts.getMap('brazil')));
  let mapError = $state<string | null>(null);

  onMount(async () => {
    if (echarts.getMap('brazil')) {
      mapReady = true;
      return;
    }
    try {
      const response = await fetch(brazilGeoUrl);
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const geoJson = await response.json();
      echarts.registerMap('brazil', geoJson);
      mapReady = true;
    } catch (err) {
      mapError =
        err instanceof Error
          ? `Não foi possível carregar o mapa GeoJSON do Brasil: ${err.message}`
          : 'Erro ao carregar mapa do Brasil.';
    }
  });

  const GRAD_COLORS: Record<string, string> = {
    'Universidade pública federal': '#1B9E77',
    'Universidade pública municipal/estadual': '#005DB7',
    'Universidade particular': '#D95F02',
    Outros: '#7A7A7A'
  };

  const TRABALHO_COLORS: Record<string, string> = {
    Sim: '#E7298A',
    Não: '#005DB7',
    'Não sabe': '#7A7A7A'
  };

  const filtered = $derived(filterMerged(merged, filters));

  const gradBreakdown = $derived(
    computeStackedBreakdown(filtered, (r) => r.graduacao_obtida_em, {
      highlightCategories: UNIVERSIDADES_PUBLICAS
    })
  );
  const publicasSeries = $derived(
    computeAnnualCumulativeSeries(filtered, (r) =>
      UNIVERSIDADES_PUBLICAS.has(r.graduacao_obtida_em)
    )
  );
  const conheceuBreakdown = $derived(computeStackedBreakdown(filtered, (r) => r.como_conheceu));
  const trabalhoBreakdown = $derived(
    computeStackedBreakdown(filtered, (r) => r.tera_necessidade_de_trabalhar)
  );
  const cidadeBreakdown = $derived(
    computeStackedBreakdown(filtered, (r) => r['Local Nascimento'], { topN: 5 })
  );
  const estadoBreakdown = $derived(
    computeStackedBreakdown(filtered, (r) => r['Estado Nascimento'], { topN: 4 })
  );

  const conheceuColors = $derived(
    buildStableColors(
      computeStackedBreakdown(merged, (r) => r.como_conheceu),
      conheceuBreakdown,
      PPGTE_PALETTE
    )
  );
  const cidadeColors = $derived(
    buildStableColors(
      computeStackedBreakdown(merged, (r) => r['Local Nascimento'], { topN: 5 }),
      cidadeBreakdown,
      PPGTE_PALETTE
    )
  );
  const estadoColors = $derived(
    buildStableColors(
      computeStackedBreakdown(merged, (r) => r['Estado Nascimento'], { topN: 4 }),
      estadoBreakdown,
      PPGTE_PALETTE
    )
  );

  const geoCities = $derived(computeGeoDistribution(filtered, 'city'));
  const geoStates = $derived(computeGeoDistribution(filtered, 'state'));

  const gradOption = $derived(buildStackedPercentOption(gradBreakdown, GRAD_COLORS));
  const publicasOption = $derived(
    buildAnnualCumulativeOption(publicasSeries, {
      barLabel: '% Pública (Anual)',
      trendLabel: 'Tendência Anual (%)',
      cumLabel: '% Pública (Acumulado)',
      barColor: '#1B9E77',
      lineColor: '#065F46',
      cumColor: '#D95F02',
      yAxisLabel: 'Representatividade (%)'
    })
  );
  const conheceuOption = $derived(buildStackedPercentOption(conheceuBreakdown, conheceuColors));
  const trabalhoOption = $derived(buildStackedPercentOption(trabalhoBreakdown, TRABALHO_COLORS));
  const cidadeOption = $derived(buildStackedPercentOption(cidadeBreakdown, cidadeColors));
  const estadoOption = $derived(buildStackedPercentOption(estadoBreakdown, estadoColors));

  const mapCitiesOption = $derived(
    buildBrazilMapOption(geoCities, {
      titleLabel: 'Ingressantes',
      color: '#005DB7',
      scaleFactor: 7
    })
  );
  const mapStatesOption = $derived(
    buildBrazilMapOption(geoStates, {
      titleLabel: 'Ingressantes',
      color: '#D95F02',
      scaleFactor: 5.5
    })
  );
</script>

<div class="space-y-6">
  {#if merged.length === 0}
    <div class="flex flex-col items-start justify-between gap-3 rounded-xl border border-[#FFBE00] bg-[#FFF8DF] p-5 sm:flex-row sm:items-center">
      <div class="flex items-start gap-3">
        <AlertTriangle class="mt-0.5 h-5 w-5 shrink-0 text-[#003063]" aria-hidden="true" />
        <div>
          <h2 class="font-display text-sm font-bold text-[#0D1117]">
            Bases de Inscrições e Discentes necessárias
          </h2>
          <p class="mt-0.5 text-xs text-[#475569]">
            As análises complementares e mapas geográficos dependem do cruzamento entre <strong>Inscrições Totais</strong> e <strong>Corpo Discente</strong>.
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
  {:else if filtered.length === 0}
    <div class="rounded-xl border border-[#DFE2EB] bg-white p-5 text-sm text-[#475569]">
      Nenhum ingressante corresponde aos filtros selecionados.
    </div>
  {:else}
    <!-- Origem da Graduação -->
    <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <ChartCard
        title="Distribuição Completa de Origem da Graduação"
        subtitle="Universidades públicas (federal e estadual/municipal *) destacadas com borda escura"
        badge="Perfil Acadêmico"
      >
        <EChart option={gradOption} height="400px" ariaLabel="Origem da graduação dos ingressantes por ano" />
      </ChartCard>

      <ChartCard
        title="Evolução do Ingresso Oriundo de Universidades Públicas"
        subtitle="Soma de instituições públicas federais, estaduais e municipais (Anual vs. Acumulado)"
        badge="Universidades Públicas"
      >
        <EChart option={publicasOption} height="400px" ariaLabel="Evolução de ingressantes de universidades públicas" />
      </ChartCard>
    </div>

    <!-- Como Conheceu & Necessidade de Trabalhar -->
    <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <ChartCard
        title="Como Conheceu o PPGTE por Ano de Ingresso"
        subtitle="Distribuição percentual dos canais de divulgação declarados na inscrição"
        badge="Divulgação"
      >
        <EChart option={conheceuOption} height="400px" ariaLabel="Canais de divulgação declarados pelos ingressantes" />
      </ChartCard>

      <ChartCard
        title="Necessidade de Trabalhar Durante o Curso"
        subtitle="Proporção anual de ingressantes que declararam necessidade de conciliar trabalho e pós-graduação"
        badge="Condição Socioeconômica"
      >
        <EChart option={trabalhoOption} height="400px" ariaLabel="Necessidade de trabalhar durante o curso" />
      </ChartCard>
    </div>

    <!-- Local e Estado de Nascimento (Empilhados) -->
    <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <ChartCard
        title="Local de Nascimento dos Ingressantes (Top 5 Cidades)"
        subtitle="Cidades menos frequentes agrupadas em 'Outros'; ausentes em 'Não informado'"
        badge="Naturalidade (Cidade)"
      >
        <EChart option={cidadeOption} height="390px" ariaLabel="Distribuição anual por cidade de nascimento" />
      </ChartCard>

      <ChartCard
        title="Estado de Nascimento dos Ingressantes (Top 4 Estados)"
        subtitle="Estados menos frequentes agrupados em 'Outros'; ausentes em 'Não informado'"
        badge="Naturalidade (UF)"
      >
        <EChart option={estadoOption} height="390px" ariaLabel="Distribuição anual por estado de nascimento" />
      </ChartCard>
    </div>

    <!-- Mapas Geográficos do Brasil -->
    <div class="grid grid-cols-1 gap-6 xl:grid-cols-2">
      <ChartCard
        title="Distribuição Geográfica por Cidade de Nascimento"
        subtitle="Mapa interativo com zoom/arrasto e tamanho proporcional ao total de ingressantes"
        badge="Mapa do Brasil"
      >
        {#if mapError}
          <p class="py-12 text-center text-sm text-[#E52207]">{mapError}</p>
        {:else if mapReady}
          <EChart option={mapCitiesOption} height="460px" ariaLabel="Mapa do Brasil por cidade de nascimento" />
          {#if geoCities.unmapped.length > 0}
            <p class="mt-2 flex items-center gap-1.5 text-[11px] text-[#7A7A7A]">
              <MapPin class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                {geoCities.unmapped.length} cidade(s) sem coordenadas cadastradas ({geoCities.unmapped.slice(0, 4).map((u) => `${u.name}: ${u.count}`).join(', ')}{geoCities.unmapped.length > 4 ? '...' : ''}).
              </span>
            </p>
          {/if}
        {:else}
          <p class="py-16 text-center text-sm text-[#7A7A7A]">Carregando malha do Brasil...</p>
        {/if}
      </ChartCard>

      <ChartCard
        title="Distribuição Geográfica por Estado de Nascimento"
        subtitle="Concentração por unidade federativa (use o scroll ou arraste para explorar o mapa)"
        badge="Mapa do Brasil"
      >
        {#if mapError}
          <p class="py-12 text-center text-sm text-[#E52207]">{mapError}</p>
        {:else if mapReady}
          <EChart option={mapStatesOption} height="460px" ariaLabel="Mapa do Brasil por estado de nascimento" />
          {#if geoStates.unmapped.length > 0}
            <p class="mt-2 flex items-center gap-1.5 text-[11px] text-[#7A7A7A]">
              <MapPin class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                {geoStates.unmapped.length} estado(s) sem coordenadas cadastradas ({geoStates.unmapped.slice(0, 4).map((u) => `${u.name}: ${u.count}`).join(', ')}).
              </span>
            </p>
          {/if}
        {:else}
          <p class="py-16 text-center text-sm text-[#7A7A7A]">Carregando malha do Brasil...</p>
        {/if}
      </ChartCard>
    </div>
  {/if}
</div>
