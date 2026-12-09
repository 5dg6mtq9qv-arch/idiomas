document.addEventListener("DOMContentLoaded", () => {
  const menuBtn = document.querySelector("[data-menu]");
  const sidebar = document.getElementById("sidebar");
  if (menuBtn && sidebar) {
    menuBtn.addEventListener("click", () => sidebar.classList.toggle("open"));
  }

  document.querySelectorAll(".message button").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest(".message").remove());
  });

  document.querySelectorAll("[data-open-modal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const dialog = document.getElementById(btn.dataset.openModal);
      if (dialog) {
        if (btn.dataset.cobroId) {
          const select = dialog.querySelector("select[name='pago-cobro']");
          const monto = dialog.querySelector("input[name='pago-monto']");
          if (select) select.value = btn.dataset.cobroId;
          if (monto && btn.dataset.saldo) monto.value = btn.dataset.saldo;
        }
        dialog.showModal();
      }
    });
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => btn.closest("dialog").close());
  });

  document.querySelectorAll("dialog[data-auto-open='true']").forEach((dialog) => {
    dialog.showModal();
  });

  document.querySelectorAll(".tabs").forEach((tabBar) => {
    const buttons = tabBar.querySelectorAll("button[data-tab]");
    buttons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const target = btn.dataset.tab;
        buttons.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        const container = tabBar.parentElement;
        container.querySelectorAll(".tab-panel").forEach((panel) => {
          panel.classList.toggle("active", panel.id === target);
        });
      });
    });
  });
});
