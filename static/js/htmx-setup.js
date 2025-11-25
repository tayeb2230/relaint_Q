/* global htmx, Alpine */

(function () {
  const getCookie = (name) => {
    const cookieValue = document.cookie
      .split("; ")
      .find((row) => row.startsWith(name + "="));
    return cookieValue ? decodeURIComponent(cookieValue.split("=")[1]) : null;
  };

  document.body.addEventListener("htmx:configRequest", (event) => {
    const csrfToken =
      getCookie("csrftoken") ||
      document.querySelector('input[name="csrfmiddlewaretoken"]')?.value;
    if (csrfToken) {
      event.detail.headers["X-CSRFToken"] = csrfToken;
    }
    event.detail.headers["X-Requested-With"] = "XMLHttpRequest";
  });

  document.body.addEventListener("htmx:beforeRequest", (event) => {
    const indicator = event.target.closest("[data-loading-indicator]");
    if (indicator) {
      indicator.classList.add("opacity-50", "pointer-events-none");
    }
  });

  document.body.addEventListener("htmx:afterSwap", (event) => {
    event.target
      .closest("[data-loading-indicator]")
      ?.classList.remove("opacity-50", "pointer-events-none");
  });

  document.body.addEventListener("htmx:responseError", (event) => {
    const message = event.detail.xhr.responseText || "Unexpected error";
    if (window.Alpine && Alpine.store("toasts")) {
      Alpine.store("toasts").add({
        message,
        type: "error"
      });
    } else {
      console.error(message);
      alert(message);
    }
  });

  document.body.addEventListener("htmx:afterRequest", (event) => {
    const toastMessage =
      event.detail.xhr.getResponseHeader("X-Toast-Message") || null;
    const modalToClose =
      event.detail.xhr.getResponseHeader("X-Modal-Close") || null;
    if (toastMessage && window.Alpine && Alpine.store("toasts")) {
      Alpine.store("toasts").add({
        message: toastMessage,
        type: "success"
      });
    }
    if (modalToClose) {
      window.dispatchEvent(
        new CustomEvent("modal-close", { detail: modalToClose })
      );
    }
  });
})();
