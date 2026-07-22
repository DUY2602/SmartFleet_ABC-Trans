document.addEventListener("DOMContentLoaded", () => {
  const serviceSelect = document.querySelector("#service_type");
  const clarificationHelp = document.querySelector("#service-help");

  const updateClarificationHelp = () => {
    if (serviceSelect && clarificationHelp) {
      clarificationHelp.hidden = serviceSelect.value !== "";
    }
  };

  if (serviceSelect) {
    serviceSelect.addEventListener("change", updateClarificationHelp);
    updateClarificationHelp();
  }

  document.querySelectorAll(".js-protected-form").forEach((form) => {
    form.addEventListener("submit", () => {
      form.querySelectorAll("button[type='submit']").forEach((button) => {
        button.disabled = true;
        button.setAttribute("aria-disabled", "true");
      });
    });
  });
});
