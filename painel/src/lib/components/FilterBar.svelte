<script lang="ts">
  import { ListFilter, X } from '@lucide/svelte';
  import {
    DEFAULT_FILTERS,
    GENERO_OPTIONS,
    NIVEL_OPTIONS,
    hasActiveFilters,
    type ChartFilters
  } from '../analytics/filters';

  interface Props {
    filters: ChartFilters;
    filteredCount: number;
    totalCount: number;
    onChange: (filters: ChartFilters) => void;
  }

  let { filters, filteredCount, totalCount, onChange }: Props = $props();

  const active = $derived(hasActiveFilters(filters));
</script>

{#snippet group<T extends string>(
  legend: string,
  name: string,
  options: Array<{ value: T; label: string }>,
  selected: T,
  onSelect: (value: T) => void
)}
  <fieldset class="flex flex-wrap items-center gap-2">
    <legend class="sr-only">Filtrar por {legend.toLowerCase()}</legend>
    <span class="text-xs font-medium text-[#475569]" aria-hidden="true">{legend}</span>
    <div class="inline-flex rounded-lg border border-[#DFE2EB] bg-[#F6F6F6] p-0.5">
      {#each options as option (option.value)}
        <label class="cursor-pointer">
          <input
            type="radio"
            class="peer sr-only"
            {name}
            value={option.value}
            checked={selected === option.value}
            onchange={() => onSelect(option.value)}
          />
          <span
            class="block rounded-md px-3 py-1.5 font-display text-xs font-semibold text-[#475569] transition hover:text-[#0D1117] peer-checked:bg-[#005DB7] peer-checked:text-white peer-checked:hover:text-white peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-[#005DB7]"
          >
            {option.label}
          </span>
        </label>
      {/each}
    </div>
  </fieldset>
{/snippet}

<section
  aria-label="Filtros dos gráficos"
  class="z-30 mb-6 flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border border-[#DFE2EB] bg-white px-4 py-3 shadow-xs sm:sticky sm:top-2"
>
  <ListFilter class="hidden h-4 w-4 text-[#005DB7] sm:block" aria-hidden="true" />
  {@render group('Nível', 'filtro-nivel', NIVEL_OPTIONS, filters.nivel, (nivel) =>
    onChange({ ...filters, nivel })
  )}
  {@render group('Gênero', 'filtro-genero', GENERO_OPTIONS, filters.genero, (genero) =>
    onChange({ ...filters, genero })
  )}

  <div class="flex items-center gap-3 sm:ml-auto">
    {#if totalCount > 0}
      <p class="text-xs text-[#475569]" aria-live="polite">
        <strong class="text-[#0D1117]">{filteredCount}</strong> de {totalCount} ingressantes
      </p>
    {/if}
    {#if active}
      <button
        type="button"
        onclick={() => onChange(DEFAULT_FILTERS)}
        class="inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-[#005DB7] transition hover:bg-[#F6F6F6] focus-visible:outline-2 focus-visible:outline-[#005DB7]"
      >
        <X class="h-3.5 w-3.5" aria-hidden="true" />
        Limpar filtros
      </button>
    {/if}
  </div>
</section>
