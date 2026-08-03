(function () {
  "use strict";

  var input = document.getElementById("photo_evidence");
  var preview = document.getElementById("pod-preview");
  var placeholder = document.getElementById("pod-upload-placeholder");
  var image = document.getElementById("pod-preview-image");
  var name = document.getElementById("pod-preview-name");
  var currentUrl = null;

  if (!input || !preview || !placeholder || !image || !name) return;

  input.addEventListener("change", function () {
    if (currentUrl) URL.revokeObjectURL(currentUrl);
    currentUrl = null;
    var file = input.files && input.files[0];
    if (!file) {
      preview.hidden = true;
      placeholder.hidden = false;
      image.removeAttribute("src");
      name.textContent = "";
      return;
    }

    currentUrl = URL.createObjectURL(file);
    image.src = currentUrl;
    name.textContent = file.name;
    placeholder.hidden = true;
    preview.hidden = false;
  });

  window.addEventListener("pagehide", function () {
    if (currentUrl) URL.revokeObjectURL(currentUrl);
  });
})();
