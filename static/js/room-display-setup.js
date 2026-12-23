(() => {
  const button = document.getElementById("ds-copy");
  const address = document.getElementById("ds-url");
  const result = document.getElementById("ds-result");
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(address.value);
      result.textContent = "Address copied.";
    } catch {
      address.focus();
      address.select();
      result.textContent = "Automatic copying is unavailable. Copy the selected address manually.";
    }
  });
})();
