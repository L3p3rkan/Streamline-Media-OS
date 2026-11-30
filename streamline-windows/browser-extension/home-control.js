(() => {
  const dashboardUrl = "http://127.0.0.1:8765/";
  const hostId = "streamline-home-control-host";

  if (window.location.origin === new URL(dashboardUrl).origin) return;
  if (document.getElementById(hostId)) return;

  const addHomeControl = () => {
    if (!document.documentElement || document.getElementById(hostId)) return;

    const host = document.createElement("div");
    host.id = hostId;
    let hideTimer;
    const shadow = host.attachShadow({ mode: "open" });

    const stylesheet = document.createElement("link");
    stylesheet.rel = "stylesheet";
    stylesheet.href = chrome.runtime.getURL("home-control.css");
    shadow.appendChild(stylesheet);

    const button = document.createElement("button");
    button.type = "button";
    button.setAttribute("aria-label", "Return to StreamMedia dashboard");
    button.title = "Return to StreamMedia";
    button.innerHTML = `
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="m3.5 10.7 8.5-7 8.5 7"></path>
        <path d="M5.8 9.8v10h12.4v-10M9.5 19.8v-6.2h5v6.2"></path>
      </svg>
    `;
    button.addEventListener("click", (event) => {
      event.preventDefault();
      event.stopPropagation();
      event.stopImmediatePropagation();
      window.location.assign(dashboardUrl);
    }, true);
    shadow.appendChild(button);
    document.documentElement.appendChild(host);

    const hideSoon = () => {
      window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(() => {
        if (!host.matches(":hover") && !button.matches(":focus-visible")) {
          host.dataset.visible = "false";
        }
      }, 1400);
    };

    document.addEventListener("pointermove", (event) => {
      if (event.clientY <= 64) {
        host.dataset.visible = "true";
        if (host.matches(":hover")) {
          window.clearTimeout(hideTimer);
        } else {
          hideSoon();
        }
      } else if (host.dataset.visible === "true") {
        hideSoon();
      }
    }, { capture: true, passive: true });

    host.addEventListener("pointerenter", () => {
      window.clearTimeout(hideTimer);
      host.dataset.visible = "true";
    });
    host.addEventListener("pointerleave", hideSoon);

    window.addEventListener("keydown", (event) => {
      const isRemoteHome = event.key === "F13" || event.code === "F13";
      const isAltHome = event.altKey && (event.key === "Home" || event.code === "Home");
      if (!isRemoteHome && !isAltHome) return;
      event.preventDefault();
      event.stopPropagation();
      event.stopImmediatePropagation();
      window.location.assign(dashboardUrl);
    }, true);
  };

  if (document.documentElement) {
    addHomeControl();
  } else {
    document.addEventListener("DOMContentLoaded", addHomeControl, { once: true });
  }
})();
