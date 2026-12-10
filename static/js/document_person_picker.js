(() => {
  // Each person list gets a search box. Typing narrows the list; one match is chosen.
  // Without JavaScript the plain list still works.
  for (const select of document.querySelectorAll('select[data-person-picker]')) {
    const options = [...select.options].filter(option => option.value);
    if (options.length < 8) continue;
    const box = document.createElement('input');
    box.type = 'search';
    box.className = 'doc-person-search';
    box.placeholder = 'Type a name';
    box.setAttribute('aria-label', 'Search ' + (select.closest('label')?.firstChild?.textContent || 'people').trim());
    box.autocomplete = 'off';
    const status = document.createElement('span');
    status.className = 'sr-only';
    status.setAttribute('aria-live', 'polite');
    select.before(box, status);
    box.addEventListener('input', () => {
      const words = box.value.toLowerCase().split(/\s+/).filter(Boolean);
      const shown = options.filter(option => {
        const match = words.every(word => option.text.toLowerCase().includes(word));
        option.hidden = !match;
        option.disabled = !match;  // Some phone pickers ignore hidden options.
        return match;
      });
      if (shown.length === 1) select.value = shown[0].value;
      else if (select.selectedOptions[0]?.hidden) select.value = '';
      status.textContent = shown.length === 1 ? shown[0].text + ' chosen' : shown.length + ' people match';
    });
  }
})();
