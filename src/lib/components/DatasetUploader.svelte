<script lang="ts">
  import {
    AlertCircle,
    CheckCircle2,
    FileSpreadsheet,
    Upload,
    X,
  } from "@lucide/svelte";
  import type {
    DatasetKey,
    DefesaRow,
    DiscenteRow,
    DocenteRow,
    InscricaoRow,
    LoadedDataset,
  } from "../types";
  import { DATASET_SCHEMAS } from "../validation/schemas";
  import { parseAndValidateDataset } from "../validation/parser";
  import Toggletip from "./Toggletip.svelte";

  interface Props {
    datasetKey: DatasetKey;
    loaded: LoadedDataset<
      InscricaoRow | DiscenteRow | DocenteRow | DefesaRow
    > | null;
    onload: (
      dataset: LoadedDataset<
        InscricaoRow | DiscenteRow | DocenteRow | DefesaRow
      >,
    ) => void;
    onclear: (key: DatasetKey) => void;
  }

  let { datasetKey, loaded, onload, onclear }: Props = $props();

  const schema = $derived(DATASET_SCHEMAS[datasetKey]);
  const inputId = $derived(`file-input-${datasetKey}`);
  const tooltipId = $derived(`toggletip-${datasetKey}`);

  let isDragging = $state(false);
  let isReading = $state(false);
  let parseException = $state<string | null>(null);
  let fileInputEl: HTMLInputElement | undefined = $state();

  async function processFile(file: File | undefined) {
    if (!file) return;
    isReading = true;
    parseException = null;
    try {
      const result = await parseAndValidateDataset(datasetKey, file);
      onload(result);
    } catch (err) {
      parseException =
        err instanceof Error
          ? err.message
          : "Erro desconhecido ao processar arquivo.";
    } finally {
      isReading = false;
      if (fileInputEl) {
        fileInputEl.value = "";
      }
    }
  }

  function handleFileChange(event: Event) {
    const target = event.currentTarget as HTMLInputElement;
    void processFile(target.files?.[0]);
  }

  function handleDrop(event: DragEvent) {
    event.preventDefault();
    isDragging = false;
    void processFile(event.dataTransfer?.files?.[0]);
  }

  function handleDragOver(event: DragEvent) {
    event.preventDefault();
    isDragging = true;
  }

  function handleDragLeave() {
    isDragging = false;
  }
</script>

<article
  class="flex flex-col justify-between rounded-xl border bg-white p-4 shadow-xs transition
    {loaded?.validation.valid
    ? 'border-[#1B9E77]/45 ring-1 ring-[#1B9E77]/15'
    : loaded && !loaded.validation.valid
      ? 'border-[#E52207]/60 bg-[#FFF5F5]/40'
      : 'border-[#DFE2EB]'}"
>
  <div>
    <div class="mb-2 flex items-start justify-between gap-2">
      <div class="min-w-0">
        <div class="flex items-center gap-1.5">
          <FileSpreadsheet
            class="h-4 w-4 shrink-0 text-[#005DB7]"
            aria-hidden="true"
          />
          <h3
            class="font-display truncate text-sm font-semibold text-[#0D1117]"
          >
            {schema.title}
          </h3>
          <Toggletip
            id={tooltipId}
            label={`Informações e cabeçalhos esperados para ${schema.title}`}
            title={`Especificação: ${schema.shortTitle}`}
            description={schema.description}
            requiredHeaders={schema.requiredHeaders}
            acceptedExtensions={schema.acceptedExtensions}
            example={schema.exampleSnippet}
          />
        </div>
        <p class="mt-0.5 text-xs text-[#7A7A7A]">
          Esperado: <code
            class="rounded bg-[#F6F6F6] px-1 py-0.5 text-[11px] text-[#003063]"
          >
            {schema.expectedFileName}
          </code>
        </p>
      </div>

      {#if loaded}
        <button
          type="button"
          onclick={() => {
            parseException = null;
            onclear(datasetKey);
          }}
          class="inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-md text-[#7A7A7A] transition hover:bg-[#F6F6F6] hover:text-[#0D1117]"
          aria-label={`Limpar arquivo ${schema.shortTitle}`}
          title="Remover arquivo"
        >
          <X class="h-3.5 w-3.5" aria-hidden="true" />
        </button>
      {/if}
    </div>

    <label
      for={inputId}
      ondrop={handleDrop}
      ondragover={handleDragOver}
      ondragleave={handleDragLeave}
      class="mt-2 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-3 py-4 text-center transition
        {isDragging
        ? 'border-[#005DB7] bg-[#FFF8DF]'
        : 'border-[#DFE2EB] bg-[#FAFDFD] hover:border-[#005DB7] hover:bg-[#F6F6F6]'}"
    >
      <input
        bind:this={fileInputEl}
        id={inputId}
        type="file"
        accept={schema.acceptAttr}
        onchange={handleFileChange}
        class="sr-only"
      />
      <Upload class="mb-1.5 h-5 w-5 text-[#005DB7]" aria-hidden="true" />
      <span class="text-xs font-medium text-[#0D1117]">
        {#if isReading}
          Lendo e validando cabeçalhos...
        {:else}
          Clique ou arraste o arquivo ({schema.acceptedExtensions.join(", ")})
        {/if}
      </span>
      <span class="mt-0.5 text-[11px] text-[#7A7A7A]">
        {schema.requiredHeaders.length} coluna(s) obrigatória(s)
      </span>
    </label>
  </div>

  <!-- Resultado da Validação -->
  <div class="mt-3 space-y-2">
    {#if parseException}
      <div
        class="flex items-start gap-2 rounded-lg border border-[#E52207]/40 bg-[#FFF5F5] p-2.5 text-xs text-[#991B1B]"
      >
        <AlertCircle
          class="mt-0.5 h-4 w-4 shrink-0 text-[#E52207]"
          aria-hidden="true"
        />
        <div>
          <p class="font-semibold">Erro na leitura do arquivo</p>
          <p class="mt-0.5">{parseException}</p>
        </div>
      </div>
    {:else if loaded}
      {#if loaded.validation.valid}
        <div
          class="rounded-lg border border-[#1B9E77]/30 bg-[#ECFDF5] p-2.5 text-xs text-[#065F46]"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="inline-flex items-center gap-1.5 font-semibold">
              <CheckCircle2
                class="h-4 w-4 shrink-0 text-[#1B9E77]"
                aria-hidden="true"
              />
              Cabeçalhos validados
            </span>
            {#if loaded.isDemo}
              <span
                class="rounded bg-[#FFBE00] px-1.5 py-0.5 text-[10px] font-bold text-[#0D1117]"
              >
                DEMO
              </span>
            {/if}
          </div>
          <p
            class="mt-1 truncate text-[11px] text-[#047857]"
            title={loaded.fileName}
          >
            Arquivo: <strong>{loaded.fileName}</strong>
          </p>
          <p class="mt-0.5 text-[11px]">
            {loaded.validation.totalRows} linha(s) lida(s)
            {#if loaded.validation.filteredRows !== undefined && loaded.validation.filteredRows !== loaded.validation.totalRows}
              · <strong>{loaded.validation.filteredRows}</strong> válida(s) para
              o PPGTE
            {/if}
          </p>
          {#if loaded.validation.warnings.length > 0}
            <ul
              class="mt-1.5 space-y-0.5 border-t border-[#1B9E77]/20 pt-1 text-[11px] text-[#92400E]"
            >
              {#each loaded.validation.warnings as warn}
                <li>• {warn}</li>
              {/each}
            </ul>
          {/if}
        </div>
      {:else}
        <div
          class="rounded-lg border border-[#E52207]/50 bg-[#FFF5F5] p-2.5 text-xs text-[#991B1B]"
        >
          <div class="flex items-center gap-1.5 font-semibold">
            <AlertCircle
              class="h-4 w-4 shrink-0 text-[#E52207]"
              aria-hidden="true"
            />
            Validação de cabeçalhos falhou
          </div>
          <p class="mt-1 truncate text-[11px]" title={loaded.fileName}>
            Arquivo: <strong>{loaded.fileName}</strong>
          </p>
          <ul class="mt-1.5 space-y-1 text-[11px]">
            {#each loaded.validation.errors as err}
              <li>• {err}</li>
            {/each}
          </ul>
          {#if loaded.validation.missingHeaders.length > 0}
            <div class="mt-2">
              <p
                class="text-[10px] font-semibold uppercase tracking-wide text-[#B91C1C]"
              >
                Colunas faltantes:
              </p>
              <div class="mt-1 flex flex-wrap gap-1">
                {#each loaded.validation.missingHeaders as col}
                  <span
                    class="rounded bg-[#FEE2E2] px-1.5 py-0.5 font-mono text-[10px] text-[#991B1B]"
                  >
                    {col}
                  </span>
                {/each}
              </div>
            </div>
          {/if}
          {#if loaded.validation.foundHeaders.length > 0}
            <div class="mt-2">
              <p
                class="text-[10px] font-semibold uppercase tracking-wide text-[#475569]"
              >
                Encontradas no arquivo:
              </p>
              <div class="mt-1 flex flex-wrap gap-1">
                {#each loaded.validation.foundHeaders.slice(0, 8) as col}
                  <span
                    class="rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-[#475569] border border-[#DFE2EB]"
                  >
                    {col}
                  </span>
                {/each}
                {#if loaded.validation.foundHeaders.length > 8}
                  <span class="text-[10px] text-[#7A7A7A]">
                    +{loaded.validation.foundHeaders.length - 8}
                  </span>
                {/if}
              </div>
            </div>
          {/if}
        </div>
      {/if}
    {:else}
      <div
        class="rounded-lg bg-[#F6F6F6] px-2.5 py-2 text-[11px] text-[#475569]"
      >
        Aguardando envio · Necessário para: <span
          class="font-medium text-[#0D1117]"
        >
          {schema.usedBy[0]}
        </span>
      </div>
    {/if}
  </div>
</article>
