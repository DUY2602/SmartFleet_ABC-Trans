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

  const previewEls = {
    pickup: document.getElementById("preview-pickup-value"),
    dropoff: document.getElementById("preview-dropoff-value"),
    goods: document.getElementById("preview-goods"),
    weight: document.getElementById("preview-weight"),
    volume: document.getElementById("preview-volume"),
  };

  const formEls = {
    pickup: document.getElementById("pickup_location"),
    dropoff: document.getElementById("dropoff_location"),
    goods: document.getElementById("goods_type"),
    weight: document.getElementById("weight_kg"),
    volume: document.getElementById("volume_m3"),
  };

  const updatePreview = () => {
    if (previewEls.pickup)
      previewEls.pickup.textContent =
        formEls.pickup?.value?.trim() || "Not specified";
    if (previewEls.dropoff)
      previewEls.dropoff.textContent =
        formEls.dropoff?.value?.trim() || "Not specified";
    if (previewEls.goods && formEls.goods) {
      const sel = formEls.goods;
      previewEls.goods.textContent =
        sel.options[sel.selectedIndex]?.text || "—";
    }
    if (previewEls.weight) {
      const v = formEls.weight?.value;
      previewEls.weight.textContent = v ? `${parseFloat(v).toFixed(3)} kg` : "—";
    }
    if (previewEls.volume) {
      const v = formEls.volume?.value;
      previewEls.volume.textContent = v ? `${parseFloat(v).toFixed(3)} m³` : "—";
    }
  };

  Object.values(formEls).forEach((el) => {
    if (el) {
      el.addEventListener("input", updatePreview);
      el.addEventListener("change", updatePreview);
    }
  });
  updatePreview();
});
