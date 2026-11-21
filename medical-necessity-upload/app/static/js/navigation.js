const appPages = {
  "/": ["Welcome to the learning portal", "Practice checking HBOT and DEXA notes and reviewing the results."],
  "/checker": ["Medical Necessity Checker", "Check a practice note or use the manual checklist."],
  "/audit": ["Audit Tool", "Add practice visits and create an audit report."],
  "/dashboard": ["Dashboard", "See your audit results and the progress you have entered for your plan."],
  "/cap": ["Corrective Action Plan", "Plan next steps and save or restore your work."],
  "/education": ["Provider Education", "Learn about the app's practice HBOT and DEXA checklists."],
  "/template": ["Documentation Template", "Create a practice HBOT or DEXA note and send it to the checker."],
};

function navigateApp(path, {replace = false, fromHistory = false, focus = true} = {}) {
  if (!Object.hasOwn(appPages, path)) return;
  if (!fromHistory && window.location.pathname !== path) {
    window.history[replace ? "replaceState" : "pushState"]({}, "", path);
  }
  document.querySelectorAll("[data-page]").forEach((section) => {
    section.classList.toggle("page-inactive", section.dataset.page !== path);
  });
  document.querySelectorAll(".site-nav a").forEach((link) => {
    if (link.getAttribute("href") === path) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  const [title, description] = appPages[path];
  document.title = `${title} | Policy Learning Portal`;
  document.getElementById("page-title").textContent = title;
  document.getElementById("page-description").textContent = description;
  document.documentElement.classList.remove("pages-loading");
  if (focus) {
    document.getElementById("page-title").focus({preventScroll: true});
    window.scrollTo(0, 0);
  }
}

document.addEventListener("click", (event) => {
  const link = event.target.closest("a[data-app-link]");
  if (!link || event.defaultPrevented || event.button !== 0 ||
      event.metaKey || event.ctrlKey || event.shiftKey || event.altKey ||
      link.hasAttribute("download") || (link.target && link.target !== "_self")) return;
  const url = new URL(link.href);
  if (url.origin !== window.location.origin || !Object.hasOwn(appPages, url.pathname)) return;
  event.preventDefault();
  navigateApp(url.pathname);
});

window.addEventListener("popstate", () => {
  navigateApp(window.location.pathname, {fromHistory: true});
});
navigateApp(window.location.pathname, {focus: false});
