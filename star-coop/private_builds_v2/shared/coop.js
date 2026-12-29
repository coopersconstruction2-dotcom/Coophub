
document.querySelectorAll("[data-theme-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    document.body.classList.toggle("high-contrast");
  });
});
