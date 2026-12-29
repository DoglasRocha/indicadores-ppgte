<script lang="ts">
  import { BarChart3, Globe2, UploadCloud } from '@lucide/svelte';
  import type {
    DatasetKey,
    DatasetState,
    DefesaRow,
    DiscenteRow,
    DocenteRow,
    InscricaoRow,
    LoadedDataset
  } from './lib/types';
  import { mergeDiscentesInscricoes } from './lib/analytics/indicators';
  import { DEFAULT_FILTERS, filterMerged, type ChartFilters } from './lib/analytics/filters';
  import { buildDemoDatasets } from './lib/data/demoData';
  import Header from './lib/components/Header.svelte';
  import Footer from './lib/components/Footer.svelte';
  import FilterBar from './lib/components/FilterBar.svelte';
  import OverviewUploadSection from './lib/sections/OverviewUploadSection.svelte';
  import IndicatorsSection from './lib/sections/IndicatorsSection.svelte';
  import ComplementaryMapsSection from './lib/sections/ComplementaryMapsSection.svelte';

  type TabKey = 'upload' | 'indicadores' | 'complementares';

  let activeTab = $state<TabKey>('upload');
  let filters = $state<ChartFilters>(DEFAULT_FILTERS);
  let datasets = $state<DatasetState>({
    inscricoes: null,
    discentes: null,
    docentes: null,
    defesas: null
  });

  const validCount = $derived(
    (['inscricoes', 'discentes', 'docentes', 'defesas'] as DatasetKey[]).filter(
      (k) => datasets[k]?.validation.valid
    ).length
  );

  const hasAnyData = $derived(
    Object.values(datasets).some((d) => d !== null)
  );

  const validInscricoes = $derived(
    datasets.inscricoes?.validation.valid ? datasets.inscricoes.rows : []
  );
  const validDiscentes = $derived(
    datasets.discentes?.validation.valid ? datasets.discentes.rows : []
  );
  const validDocentes = $derived(
    datasets.docentes?.validation.valid ? datasets.docentes.rows : []
  );
  const validDefesas = $derived(
    datasets.defesas?.validation.valid ? datasets.defesas.rows : []
  );

  const merged = $derived(mergeDiscentesInscricoes(validDiscentes, validInscricoes));
  const filteredCount = $derived(filterMerged(merged, filters).length);
  const showFilters = $derived(
    merged.length > 0 || (activeTab === 'indicadores' && validDefesas.length > 0)
  );

  function handleUpload(
    dataset: LoadedDataset<InscricaoRow | DiscenteRow | DocenteRow | DefesaRow>
  ) {
    datasets = {
      ...datasets,
      [dataset.key]: dataset
    };
  }

  function handleClear(key: DatasetKey) {
    datasets = {
      ...datasets,
      [key]: null
    };
  }

  function handleLoadDemo() {
    datasets = buildDemoDatasets();
    if (activeTab === 'upload') {
      activeTab = 'indicadores';
    }
  }

  function handleResetAll() {
    filters = DEFAULT_FILTERS;
    datasets = {
      inscricoes: null,
      discentes: null,
      docentes: null,
      defesas: null
    };
  }

  const tabs: Array<{ id: TabKey; label: string }> = [
    { id: 'upload', label: 'Visão Geral & Upload' },
    { id: 'indicadores', label: 'Indicadores Oficiais (IDI / Evolução / ICDB)' },
    { id: 'complementares', label: 'Análises Complementares & Mapas' }
  ];

  function handleTabKeydown(event: KeyboardEvent, index: number) {
    let nextIndex = index;
    if (event.key === 'ArrowRight') {
      nextIndex = (index + 1) % tabs.length;
    } else if (event.key === 'ArrowLeft') {
      nextIndex = (index - 1 + tabs.length) % tabs.length;
    } else if (event.key === 'Home') {
      nextIndex = 0;
    } else if (event.key === 'End') {
      nextIndex = tabs.length - 1;
    } else {
      return;
    }
    event.preventDefault();
    const nextTab = tabs[nextIndex];
    activeTab = nextTab.id;
    document.getElementById(`tab-${nextTab.id}`)?.focus();
  }
</script>

<div class="flex min-h-screen flex-col bg-[#FAFDFD]">
  <Header
    {validCount}
    {hasAnyData}
    onLoadDemo={handleLoadDemo}
    onResetAll={handleResetAll}
  />

  <!-- Barra de Abas Acessível -->
  <nav class="border-b border-[#DFE2EB] bg-white" aria-label="Seções do painel">
    <div class="mx-auto max-w-7xl px-4">
      <div
        role="tablist"
        aria-label="Visualizações do Dashboard PPGTE"
        class="flex overflow-x-auto"
      >
        {#each tabs as tab, idx}
          {@const selected = activeTab === tab.id}
          <button
            id={`tab-${tab.id}`}
            type="button"
            role="tab"
            aria-selected={selected}
            tabindex={selected ? 0 : -1}
            onclick={() => (activeTab = tab.id)}
            onkeydown={(e) => handleTabKeydown(e, idx)}
            class="inline-flex items-center gap-2 px-4 py-3.5 font-display text-xs font-semibold whitespace-nowrap transition focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-[#005DB7] sm:text-sm
              {selected ? 'text-[#005DB7]' : 'text-[#475569] hover:text-[#0D1117]'}"
          >
            {#if tab.id === 'upload'}
              <UploadCloud class="h-4 w-4" aria-hidden="true" />
            {:else if tab.id === 'indicadores'}
              <BarChart3 class="h-4 w-4" aria-hidden="true" />
            {:else}
              <Globe2 class="h-4 w-4" aria-hidden="true" />
            {/if}
            <span>{tab.label}</span>
          </button>
        {/each}
      </div>
    </div>
  </nav>

  <!-- Conteúdo Principal -->
  <main class="mx-auto w-full max-w-7xl flex-1 px-4 py-6">
    {#if activeTab !== 'upload' && showFilters}
      <FilterBar
        {filters}
        {filteredCount}
        totalCount={merged.length}
        onChange={(next) => (filters = next)}
      />
    {/if}
    {#if activeTab === 'upload'}
      <div role="tabpanel" aria-labelledby="tab-upload">
        <OverviewUploadSection
          {datasets}
          {merged}
          onUpload={handleUpload}
          onClear={handleClear}
          onNavigateTab={(tab) => (activeTab = tab)}
        />
      </div>
    {:else if activeTab === 'indicadores'}
      <div role="tabpanel" aria-labelledby="tab-indicadores">
        <IndicatorsSection
          {merged}
          {filters}
          docentes={validDocentes}
          defesas={validDefesas}
          onGoToUpload={() => (activeTab = 'upload')}
        />
      </div>
    {:else}
      <div role="tabpanel" aria-labelledby="tab-complementares">
        <ComplementaryMapsSection
          {merged}
          {filters}
          onGoToUpload={() => (activeTab = 'upload')}
        />
      </div>
    {/if}
  </main>

  <Footer />
</div>
