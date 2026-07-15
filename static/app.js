async function logPractice(category, btn) {
  const res = await fetch("/log", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ category }),
  });
  if (!res.ok) {
    console.error("Failed to log practice", await res.text());
    return;
  }
  const data = await res.json();
  applyUpdate(data);

  btn.classList.add("flash");
  setTimeout(() => btn.classList.remove("flash"), 200);
}

function setTicks(container, count) {
  if (!container) return;
  container.querySelectorAll(".seed-dot").forEach((dot, i) => {
    dot.classList.toggle("hit", i < count);
  });
}

function applyUpdate(data) {
  const ringCount = document.getElementById("ring-count");
  if (ringCount) ringCount.textContent = data.total;

  const ringProgress = document.getElementById("ring-progress");
  if (ringProgress) ringProgress.setAttribute("stroke-dashoffset", data.ring_offset);

  const heading = document.getElementById("hero-heading");
  const sub = document.getElementById("hero-sub");
  if (heading && sub) {
    if (data.goal_met) {
      heading.textContent = "Nice work — today's goal is met.";
      sub.textContent = `You've logged ${data.total} of ${data.goal} practices today across ${Object.keys(data.counts).join(", ")}. Tap a language below any time you finish another.`;
    } else {
      heading.textContent = "Keep going — log a practice below.";
      sub.textContent = `You've logged ${data.total} of ${data.goal} practices today. ${data.goal - data.total} more to hit today's goal.`;
    }
  }

  for (const [category, count] of Object.entries(data.counts)) {
    const countEl = document.querySelector(`[data-count-for="${category}"]`);
    if (countEl) countEl.textContent = count;
    setTicks(document.querySelector(`[data-ticks-for="${category}"]`), count);
  }

  for (const [category, total] of Object.entries(data.all_time || {})) {
    const el = document.querySelector(`[data-alltime-for="${category}"]`);
    if (el) el.textContent = total;
  }

  const streakDots = document.getElementById("streak-dots");
  if (streakDots && data.recent_days) {
    const dots = streakDots.querySelectorAll(".seed-dot");
    data.recent_days.forEach((hit, i) => {
      if (dots[i]) dots[i].classList.toggle("hit", hit);
    });
  }

  const streakText = document.getElementById("streak-text");
  if (streakText) streakText.textContent = data.streak;
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".lang-card").forEach((btn) => {
    btn.addEventListener("click", () => logPractice(btn.dataset.category, btn));
  });

  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const root = document.documentElement;
      const current = root.getAttribute("data-theme") ||
        (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      root.setAttribute("data-theme", current === "dark" ? "light" : "dark");
    });
  }
});
