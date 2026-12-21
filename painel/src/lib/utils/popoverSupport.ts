let initialized = false;

export async function ensurePopoverSupport(): Promise<void> {
  if (initialized || typeof window === 'undefined') return;
  initialized = true;

  // Feature-detect native popover API before loading polyfill
  if (!Object.hasOwn(HTMLElement.prototype, 'popover')) {
    await import('@oddbird/popover-polyfill');
  }

  // Fallback for browsers that support popover="auto" but treat popover="hint" as "manual"
  const probe = document.createElement('div');
  probe.setAttribute('popover', 'hint');
  if (probe.popover !== 'hint') {
    document.addEventListener(
      'beforetoggle',
      (event: Event) => {
        const toggleEvent = event as ToggleEvent;
        const target = toggleEvent.target;
        if (!(target instanceof HTMLElement)) return;
        const isToggletip =
          target.getAttribute('popover') === 'hint' &&
          target.id &&
          document.querySelector(`[popovertarget="${CSS.escape(target.id)}"]`);
        if (toggleEvent.newState === 'open' && isToggletip) {
          target.setAttribute('popover', 'auto');
        }
      },
      true
    );
  }
}
