<script lang="ts">
  import { Database, RotateCcw, Sparkles } from '@lucide/svelte';

  interface Props {
    validCount: number;
    hasAnyData: boolean;
    onLoadDemo: () => void;
    onResetAll: () => void;
  }

  let { validCount, hasAnyData, onLoadDemo, onResetAll }: Props = $props();
</script>

<header class="border-b border-[#DFE2EB] bg-white shadow-xs">
  <!-- Faixa Institucional UTFPR Amarela -->
  <div class="bg-[#FFBE00] px-4 py-1.5 text-[#0D1117]">
    <div class="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 text-xs font-semibold">
      <div class="flex items-center gap-2">
        <span class="inline-block h-2 w-2 rounded-full bg-[#001C3A]" aria-hidden="true"></span>
        <span>UTFPR — Universidade Tecnológica Federal do Paraná · Câmpus Curitiba</span>
      </div>
      <a
        href="https://www.utfpr.edu.br/cursos/programas-de-pos-graduacao/ppgte-ct"
        target="_blank"
        rel="noopener noreferrer"
        class="underline decoration-[#001C3A]/40 underline-offset-2 hover:text-[#003063]"
      >
        Portal Oficial PPGTE-CT
      </a>
    </div>
  </div>

  <!-- Cabeçalho Principal -->
  <div class="mx-auto flex max-w-7xl flex-col gap-4 px-4 py-5 sm:flex-row sm:items-center sm:justify-between">
    <div class="flex items-center gap-3.5">
      <!-- Marca geométrica inspirada na identidade UTFPR/PPGTE -->
      <div
        class="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-[#001C3A] text-[#FFBE00] shadow-sm"
        aria-hidden="true"
      >
        <svg viewBox="0 0 36 36" class="h-7 w-7 fill-current">
          <rect x="4" y="6" width="8" height="24" rx="1.5" fill="#FFBE00" />
          <rect x="14" y="12" width="8" height="18" rx="1.5" fill="#FFFFFF" />
          <rect x="24" y="6" width="8" height="24" rx="1.5" fill="#A9C7FF" />
        </svg>
      </div>
      <div>
        <p class="text-xs font-semibold tracking-wider text-[#005DB7] uppercase">
          Programa de Pós-Graduação em Tecnologia e Sociedade
        </p>
        <h1 class="font-display text-xl font-bold tracking-tight text-[#0D1117] sm:text-2xl">
          Painel de Indicadores PPGTE
        </h1>
      </div>
    </div>

    <div class="flex flex-wrap items-center gap-2.5">
      <div
        class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE2EB] bg-[#F6F6F6] px-3 py-2 text-xs font-medium text-[#0D1117]"
      >
        <Database class="h-3.5 w-3.5 text-[#005DB7]" aria-hidden="true" />
        <span>Bases válidas: <strong>{validCount}/4</strong></span>
      </div>

      <button
        type="button"
        onclick={onLoadDemo}
        class="inline-flex items-center gap-1.5 rounded-lg bg-[#FFBE00] px-3.5 py-2 font-display text-xs font-bold text-[#0D1117] shadow-xs transition hover:bg-[#FCBC00] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#005DB7]"
      >
        <Sparkles class="h-3.5 w-3.5" aria-hidden="true" />
        Carregar dados de demonstração
      </button>

      {#if hasAnyData}
        <button
          type="button"
          onclick={onResetAll}
          class="inline-flex items-center gap-1.5 rounded-lg border border-[#DFE2EB] bg-white px-3 py-2 text-xs font-medium text-[#475569] transition hover:bg-[#F6F6F6] hover:text-[#0D1117]"
        >
          <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
          Limpar tudo
        </button>
      {/if}
    </div>
  </div>
</header>
