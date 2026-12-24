// Keep the private URL in its original field, including when the clipboard is unavailable.
(function () {
  const copy = document.getElementById("feed-copy");
  const address = document.querySelector("#calendar-feed .feed-address");
  const input = address.querySelector("input");
  const status = document.getElementById("feed-copy-status");
  copy.hidden = false;
  input.addEventListener("click", () => input.select());
  address.addEventListener("toggle", () => {
    if (!address.open) status.textContent = "";
  });
  copy.addEventListener("click", async () => {
    status.textContent = "";
    try {
      await navigator.clipboard.writeText(input.value);
      status.textContent = "Link copied. Paste it into your calendar app.";
    } catch {
      address.open = true;
      status.textContent = "Copy the selected link using your device’s Copy command.";
      input.focus();
      input.select();
    }
  });
})();
