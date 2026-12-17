<script lang="ts">
  import { onDestroy, onMount } from 'svelte';
  import * as echarts from 'echarts';
  import type { ECharts, EChartsCoreOption } from 'echarts';

  interface Props {
    option: EChartsCoreOption;
    height?: string;
    ariaLabel?: string;
  }

  let { option, height = '420px', ariaLabel = 'Gráfico interativo' }: Props = $props();

  let container: HTMLDivElement | undefined = $state();
  let chart: ECharts | null = null;
  let resizeObserver: ResizeObserver | null = null;

  onMount(() => {
    if (!container) return;
    chart = echarts.init(container, undefined, { renderer: 'canvas' });
    chart.setOption(option);

    resizeObserver = new ResizeObserver(() => {
      chart?.resize();
    });
    resizeObserver.observe(container);
  });

  $effect(() => {
    if (chart && option) {
      chart.setOption(option, { notMerge: true, lazyUpdate: true });
    }
  });

  onDestroy(() => {
    resizeObserver?.disconnect();
    chart?.dispose();
    chart = null;
  });
</script>

<div
  bind:this={container}
  style:height={height}
  class="w-full min-h-[260px]"
  role="img"
  aria-label={ariaLabel}
></div>
