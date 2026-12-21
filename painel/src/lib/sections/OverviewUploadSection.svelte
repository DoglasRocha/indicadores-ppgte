<script lang="ts">
  import { ArrowRight, GraduationCap, ShieldCheck, Users, UserCheck } from '@lucide/svelte';
  import type {
    DatasetKey,
    DatasetState,
    DefesaRow,
    DiscenteRow,
    DocenteRow,
    InscricaoRow,
    LoadedDataset,
    MergedDiscenteRow
  } from '../types';
  import DatasetUploader from '../components/DatasetUploader.svelte';

  interface Props {
    datasets: DatasetState;
    merged: MergedDiscenteRow[];
    onUpload: (dataset: LoadedDataset<InscricaoRow | DiscenteRow | DocenteRow | DefesaRow>) => void;
    onClear: (key: DatasetKey) => void;
    onNavigateTab: (tab: 'indicadores' | 'complementares') => void;
  }

  let { datasets, merged, onUpload, onClear, onNavigateTab }: Props = $props();

  const keys: DatasetKey[] = ['inscricoes', 'discentes', 'docentes', 'defesas'];

  const totalInscricoesPpgte = $derived(
    datasets.inscricoes?.validation.valid ? datasets.inscricoes.rows.length : 0
  );
  const totalIngressantesPareados = $derived(merged.length);
  const totalDocentes = $derived(
    datasets.docentes?.validation.valid ? datasets.docentes.rows.length : 0
  );
  const totalDefesas = $derived(
    datasets.defesas?.validation.valid ? datasets.defesas.rows.length : 0
  );
</script>

<div class="space-y-6">
  <!-- Introdução -->
  <div class="rounded-xl border border-[#DFE2EB] bg-white p-5 shadow-xs">
    <div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
      <div class="max-w-3xl">
        <h2 class="font-display text-lg font-bold text-[#0D1117]">
          Entrada de Dados e Validação de Cabeçalhos
        </h2>
        <p class="mt-1 text-sm text-[#475569]">
          Envie os arquivos CSV/XLSX gerados pelo programa para atualizar todos os gráficos dinamicamente.
          Passe o mouse ou clique no ícone <strong class="text-[#005DB7]">?</strong> de cada entrada para consultar os cabeçalhos obrigatórios.
        </p>
      </div>

      {#if totalIngressantesPareados > 0 || totalDefesas > 0}
        <div class="flex flex-wrap gap-2">
          <button
            type="button"
            onclick={() => onNavigateTab('indicadores')}
            class="inline-flex items-center gap-1.5 rounded-lg bg-[#005DB7] px-3.5 py-2 font-display text-xs font-semibold text-white shadow-xs transition hover:bg-[#00468C]"
          >
            Ver Indicadores Oficiais
            <ArrowRight class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onclick={() => onNavigateTab('complementares')}
            class="inline-flex items-center gap-1.5 rounded-lg border border-[#005DB7] bg-white px-3.5 py-2 font-display text-xs font-semibold text-[#005DB7] transition hover:bg-[#F6F6F6]"
          >
            Ver Perfil e Mapas
            <ArrowRight class="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </div>
      {/if}
    </div>
  </div>

  <!-- Grade dos 4 Inputs de Upload -->
  <div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
    {#each keys as key}
      <DatasetUploader
        datasetKey={key}
        loaded={datasets[key]}
        onload={onUpload}
        onclear={onClear}
      />
    {/each}
  </div>

  <!-- Resumo Numérico (KPIs) -->
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
    <div class="rounded-xl border border-[#DFE2EB] bg-white p-4 shadow-xs">
      <div class="flex items-center justify-between text-[#475569]">
        <span class="text-xs font-medium">Inscrições PPGTE</span>
        <Users class="h-4 w-4 text-[#005DB7]" aria-hidden="true" />
      </div>
      <p class="mt-2 font-display text-2xl font-bold text-[#0D1117]">
        {totalInscricoesPpgte}
      </p>
      <p class="mt-0.5 text-[11px] text-[#7A7A7A]">Mestrado [246] + Doutorado [247]</p>
    </div>

    <div class="rounded-xl border border-[#DFE2EB] bg-white p-4 shadow-xs">
      <div class="flex items-center justify-between text-[#475569]">
        <span class="text-xs font-medium">Discentes Pareados (CPF)</span>
        <UserCheck class="h-4 w-4 text-[#1B9E77]" aria-hidden="true" />
      </div>
      <p class="mt-2 font-display text-2xl font-bold text-[#0D1117]">
        {totalIngressantesPareados}
      </p>
      <p class="mt-0.5 text-[11px] text-[#7A7A7A]">Base cruzada discentes × inscrições</p>
    </div>

    <div class="rounded-xl border border-[#DFE2EB] bg-white p-4 shadow-xs">
      <div class="flex items-center justify-between text-[#475569]">
        <span class="text-xs font-medium">Corpo Docente</span>
        <GraduationCap class="h-4 w-4 text-[#D95F02]" aria-hidden="true" />
      </div>
      <p class="mt-2 font-display text-2xl font-bold text-[#0D1117]">
        {totalDocentes}
      </p>
      <p class="mt-0.5 text-[11px] text-[#7A7A7A]">Docentes cadastrados na série</p>
    </div>

    <div class="rounded-xl border border-[#DFE2EB] bg-white p-4 shadow-xs">
      <div class="flex items-center justify-between text-[#475569]">
        <span class="text-xs font-medium">Defesas Registradas</span>
        <ShieldCheck class="h-4 w-4 text-[#003063]" aria-hidden="true" />
      </div>
      <p class="mt-2 font-display text-2xl font-bold text-[#0D1117]">
        {totalDefesas}
      </p>
      <p class="mt-0.5 text-[11px] text-[#7A7A7A]">Avaliadas para o ICDB</p>
    </div>
  </div>
</div>
