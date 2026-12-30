// Lightweight lightbox for the sample-work screenshots.
(function () {
  const dialog = document.getElementById("lightbox");
  if (!dialog || typeof dialog.showModal !== "function") return;

  const img = dialog.querySelector("img");
  const caption = dialog.querySelector(".lightbox-caption");
  const closeButton = dialog.querySelector(".lightbox-close");

  function openLightbox(button) {
    const full = button.getAttribute("data-full");
    if (!full) return;
    img.src = full;
    img.alt = button.querySelector("img")?.alt || "";
    caption.textContent = button.getAttribute("data-caption") || "";
    dialog.showModal();
    closeButton.focus();
  }

  document.querySelectorAll(".shot").forEach((button) => {
    button.addEventListener("click", () => openLightbox(button));
  });

  closeButton.addEventListener("click", () => dialog.close());

  // Close when clicking the backdrop outside the dialog content.
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });

  dialog.addEventListener("close", () => {
    img.removeAttribute("src");
  });
})();
