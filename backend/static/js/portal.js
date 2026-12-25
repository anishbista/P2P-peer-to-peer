// The portal works without this file, except for the menu on a small screen.
(() => {
  const button = document.querySelector(".menu-button");
  const side = document.getElementById("side");

  function show(open) {
    document.body.classList.toggle("side-open", open);
    button.setAttribute("aria-expanded", String(open));
    if (open) side.querySelector("a").focus();
  }

  button.addEventListener("click", () => show(!document.body.classList.contains("side-open")));
  document.querySelector("[data-close-side]").addEventListener("click", () => show(false));

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && document.body.classList.contains("side-open")) {
      show(false);
      button.focus();
    }
    // "/" jumps to the search, but not while someone types a text with a slash in it.
    const typing = event.target.closest("input, textarea, select, [contenteditable]");
    const search = document.querySelector(".find input");
    if (event.key === "/" && !typing && !event.ctrlKey && !event.metaKey && search) {
      event.preventDefault();
      search.select();
    }
  });
})();
