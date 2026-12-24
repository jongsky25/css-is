(() => {
  const button = document.getElementById("gt-copy");
  if (!button) return;
  const code = document.getElementById("gt-code");
  const result = document.getElementById("gt-result");
  button.hidden = false;
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(code.textContent);
      result.textContent = "Reference copied.";
    } catch {
      code.focus();
      window.getSelection().selectAllChildren(code);
      result.textContent = "Reference selected. Use your device’s Copy command.";
    }
  });
})();
