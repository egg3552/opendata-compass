document.addEventListener("DOMContentLoaded", () => {
  const status = document.querySelector("#integration-status");
  if (status) {
    fetch("/status/", { headers: { "X-Requested-With": "fetch" } })
      .then((response) => response.text())
      .then((html) => { status.innerHTML = html; })
      .catch(() => { status.innerHTML = '<span class="status-dot offline"></span> DataHub MCP unavailable'; });
  }
  const input = document.querySelector("#id_question");
  document.querySelectorAll("[data-query]").forEach((button) => {
    button.addEventListener("click", () => {
      if (!input) return;
      input.value = button.dataset.query;
      input.focus();
      input.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  });
});
