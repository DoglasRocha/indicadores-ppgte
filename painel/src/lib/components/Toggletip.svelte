<script lang="ts">
  import { onMount } from 'svelte';
  import { HelpCircle } from '@lucide/svelte';
  import { ensurePopoverSupport } from '../utils/popoverSupport';

  interface Props {
    id: string;
    label: string;
    title: string;
    description: string;
    requiredHeaders?: string[];
    acceptedExtensions?: string[];
    example?: string;
  }

  let {
    id,
    label,
    title,
    description,
    requiredHeaders = [],
    acceptedExtensions = [],
    example = ''
  }: Props = $props();

  let expanded = $state(false);
  let popoverEl: HTMLDivElement | undefined = $state();
  let triggerEl: HTMLButtonElement | undefined = $state();
  let hoverCloseTimer: ReturnType<typeof setTimeout> | null = null;

  onMount(() => {
    void ensurePopoverSupport();
  });

  function cancelClose() {
    if (hoverCloseTimer) {
      clearTimeout(hoverCloseTimer);
      hoverCloseTimer = null;
    }
  }

  function scheduleClose() {
    cancelClose();
    hoverCloseTimer = setTimeout(() => {
      if (popoverEl?.matches(':popover-open')) {
        popoverEl.hidePopover();
      }
    }, 180);
  }

  function openPopover() {
    cancelClose();
    if (popoverEl && !popoverEl.matches(':popover-open')) {
      try {
        (
          popoverEl as unknown as {
            showPopover: (options?: { source?: HTMLElement }) => void;
          }
        ).showPopover({ source: triggerEl });
      } catch {
        popoverEl.showPopover();
      }
    }
  }

  function handleToggle(event: ToggleEvent) {
    expanded = event.newState === 'open';
  }
</script>

<span class="relative inline-flex items-center">
  <button
    bind:this={triggerEl}
    type="button"
    class="inline-flex h-6 w-6 items-center justify-center rounded-full border border-[#DFE2EB] bg-[#F6F6F6] text-[#005DB7] transition hover:border-[#005DB7] hover:bg-[#FFF8DF] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#005DB7]"
    popovertarget={id}
    popovertargetaction="show"
    {...({ interestfor: id } as Record<string, string>)}
    aria-label={label}
    aria-expanded={expanded}
    onmouseenter={openPopover}
    onmouseleave={scheduleClose}
    onfocus={openPopover}
    onblur={scheduleClose}
  >
    <HelpCircle class="h-3.5 w-3.5" aria-hidden="true" />
  </button>

  <div
    bind:this={popoverEl}
    {id}
    popover="hint"
    role="tooltip"
    class="toggletip-panel"
    ontoggle={handleToggle}
    onmouseenter={cancelClose}
    onmouseleave={scheduleClose}
  >
    <div class="space-y-2 text-left">
      <div class="flex items-center justify-between gap-2 border-b border-white/15 pb-1.5">
        <span class="font-display text-xs font-semibold tracking-wide text-[#FFBE00] uppercase">
          {title}
        </span>
        {#if acceptedExtensions.length > 0}
          <span class="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[10px] text-[#A9C7FF]">
            {acceptedExtensions.join(' ')}
          </span>
        {/if}
      </div>

      <p class="text-xs leading-relaxed text-[#EFF1F1]">{description}</p>

      {#if requiredHeaders.length > 0}
        <div>
          <p class="mb-1 text-[11px] font-semibold text-[#A9C7FF]">Cabeçalhos obrigatórios:</p>
          <ul class="flex flex-wrap gap-1">
            {#each requiredHeaders as col}
              <li class="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[10px] text-white">
                {col}
              </li>
            {/each}
          </ul>
        </div>
      {/if}

      {#if example}
        <div class="rounded bg-black/30 p-1.5 font-mono text-[10px] text-[#DFE2EB] break-all">
          {example}
        </div>
      {/if}
    </div>
  </div>
</span>
