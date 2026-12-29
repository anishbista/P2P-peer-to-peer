// The dashboard works without this file: every click then opens the page again.
(() => {
  const EVERY = 60_000;
  let asked = 0;

  const live = () => document.getElementById("live");
  const say = (text) => { live().querySelector("[data-live-note]").textContent = text; };

  // The same page from the server, and only the part that changes is put in.
  async function load(address) {
    const mine = ++asked;
    live().setAttribute("aria-busy", "true");
    try {
      const response = await fetch(address, { credentials: "same-origin" });
      const next = new DOMParser().parseFromString(await response.text(), "text/html").getElementById("live");
      if (mine !== asked) return;
      // Signed out, no access any more, or another date in the top bar: open the page as usual.
      if (response.redirected || response.status === 403 || (next && next.dataset.day !== live().dataset.day)) {
        location.assign(address);
        return;
      }
      if (!response.ok || !next) throw new Error(String(response.status));
      swap(next);
      // The button that changes the look comes back to this address.
      const back = document.querySelector('.bar input[name="next"]');
      if (back) back.value = location.pathname + location.search;
      say(". Updates by itself every minute");
    } catch {
      if (mine === asked) say(". Could not update, trying again in a minute");
    } finally {
      if (mine === asked) live().removeAttribute("aria-busy");
    }
  }

  function swap(next) {
    const place = [...live().querySelectorAll("a, summary, button, [tabindex]")].indexOf(document.activeElement);
    const open = [...live().querySelectorAll("details[open]")].map((item) => item.id);
    live().replaceWith(document.adoptNode(next));
    for (const id of open) document.getElementById(id)?.setAttribute("open", "");
    if (place >= 0) live().querySelectorAll("a, summary, button, [tabindex]")[place]?.focus({ preventScroll: true });
  }

  document.addEventListener("click", (event) => {
    const link = event.target.closest('#live a[href^="?"]');
    if (!link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.pushState(null, "", link.href);
    load(link.href);
  });
  addEventListener("popstate", () => load(location.href));

  setInterval(() => { if (!document.hidden) load(location.href); }, EVERY);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) load(location.href); });
  say(". Updates by itself every minute");
})();
