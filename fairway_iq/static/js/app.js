document.addEventListener("DOMContentLoaded", () => {
  const menu = document.getElementById("menuButton");
  const sidebar = document.getElementById("sidebar");
  if (menu && sidebar) {
    menu.addEventListener("click", () => sidebar.classList.toggle("open"));
    document.addEventListener("click", (event) => {
      if (!sidebar.contains(event.target) && event.target !== menu) sidebar.classList.remove("open");
    });
  }

  document.querySelectorAll(".toast button").forEach(button => {
    button.addEventListener("click", () => button.parentElement.remove());
  });
  setTimeout(() => document.querySelectorAll(".toast").forEach(t => t.classList.add("fade")), 5000);

  const canvas = document.getElementById("scoreChart");
  if (canvas && window.Chart) {
    const points = JSON.parse(canvas.dataset.points || "[]");
    new Chart(canvas, {
      type: "line",
      data: {
        labels: points.map(p => p.label),
        datasets: [{
          data: points.map(p => p.score),
          borderColor: "#c7f36a",
          backgroundColor: "rgba(199,243,106,.12)",
          pointBackgroundColor: "#c7f36a",
          borderWidth: 3,
          pointRadius: 4,
          tension: .35,
          fill: true
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: {
            reverse: true,
            ticks: { color: "#91a29b", precision: 0 },
            grid: { color: "rgba(255,255,255,.06)" },
            border: { display: false }
          },
          x: {
            ticks: { color: "#91a29b" },
            grid: { display: false },
            border: { display: false }
          }
        }
      }
    });
  }

  const fileInput = document.querySelector(".drop-zone input");
  if (fileInput) {
    fileInput.addEventListener("change", () => {
      const label = fileInput.closest(".drop-zone");
      const title = label.querySelector("b");
      if (fileInput.files.length) title.textContent = fileInput.files[0].name;
    });
  }
});
