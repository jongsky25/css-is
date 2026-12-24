(() => {
  const form = document.getElementById("rd-form");
  if (!form) return;
  const note = form.elements.note;
  const label = document.getElementById("rd-label");
  const submit = form.querySelector("button[type=submit]");

  function update() {
    const action = form.elements.action.value;
    const decline = action === "decline";
    note.required = decline;
    note.setCustomValidity(decline && note.value && !note.value.trim() ? "Enter a reason for declining." : "");
    label.textContent = decline ? "Reason (required)" : "Note (optional)";
    submit.textContent = decline ? "Confirm decline" : action === "approve" ? "Confirm approval" : "Confirm decision";
    submit.classList.toggle("danger", decline);
  }
  form.addEventListener("input", () => {
    const error = document.getElementById("rd-error");
    if (error) {
      error.hidden = true;
      note.removeAttribute("aria-invalid");
      note.setAttribute("aria-describedby", "rd-hint");
    }
    update();
  });
  window.addEventListener("pageshow", () => {
    submit.disabled = false;
    submit.classList.remove("loading");
    update();
  });
  update();
})();
