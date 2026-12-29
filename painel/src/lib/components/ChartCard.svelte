<script lang="ts">
  import type { Snippet } from 'svelte';
  import Toggletip from './Toggletip.svelte';

  interface Props {
    title: string;
    subtitle?: string;
    badge?: string;
    tipId?: string;
    tipTitle?: string;
    tipDescription?: string;
    note?: string;
    children: Snippet;
  }

  let {
    title,
    subtitle = '',
    badge = '',
    tipId = '',
    tipTitle = '',
    tipDescription = '',
    note = '',
    children
  }: Props = $props();
</script>

<section class="rounded-xl border border-[#DFE2EB] bg-white p-4 shadow-xs sm:p-5">
  <header class="mb-3 flex flex-wrap items-start justify-between gap-2 border-b border-[#DFE2EB]/70 pb-3">
    <div class="min-w-0">
      <div class="flex flex-wrap items-center gap-2">
        <h3 class="font-display text-base font-semibold text-[#0D1117]">
          {title}
        </h3>
        {#if badge}
          <span class="rounded-full bg-[#FFF8DF] px-2.5 py-0.5 text-[11px] font-semibold text-[#003063] border border-[#FFBE00]/50">
            {badge}
          </span>
        {/if}
        {#if tipId && tipDescription}
          <Toggletip
            id={tipId}
            label={`Metodologia do indicador: ${title}`}
            title={tipTitle || title}
            description={tipDescription}
          />
        {/if}
      </div>
      {#if subtitle}
        <p class="mt-0.5 text-xs text-[#475569]">{subtitle}</p>
      {/if}
    </div>
  </header>

  {#if note}
    <p class="mb-3 rounded-md border-l-4 border-[#005DB7] bg-[#F6F6F6] px-3 py-2 text-xs text-[#475569]">
      {note}
    </p>
  {/if}

  <div>
    {@render children()}
  </div>
</section>
