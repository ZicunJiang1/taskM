function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return parts.pop().split(";").shift();
  return null;
}

function showCenterToast(text) {
  const toastEl = document.getElementById("centerToast");
  const bodyEl = document.getElementById("centerToastBody");
  if (!toastEl || !bodyEl) return;

  bodyEl.textContent = text;
  const toast = bootstrap.Toast.getOrCreateInstance(toastEl, { delay: 1800, autohide: true });
  toast.show();
}

async function postToggleDone(url) {
  const csrftoken = getCookie("csrftoken");
  const res = await fetch(url, {
    method: "POST",
    headers: {
      "X-CSRFToken": csrftoken,
      "X-Requested-With": "XMLHttpRequest",
    },
  });
  return await res.json();
}

function ensureDoneBadge(cardEl, done) {
  const badges = cardEl.querySelector(".task-badges");
  if (!badges) return;

  const existing = badges.querySelector("[data-done-badge='1']");
  if (done) {
    if (!existing) {
      const span = document.createElement("span");
      span.className = "badge text-bg-success";
      span.textContent = "Done";
      span.setAttribute("data-done-badge", "1");
      badges.appendChild(span);
    }
  } else {
    if (existing) existing.remove();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-toggle-done]").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      e.stopPropagation();

      const url = btn.getAttribute("data-url");
      if (!url) return;

      const wrap = btn.closest(".task-card-wrap");
      const card = wrap ? wrap.querySelector(".task-card") : null;

      btn.disabled = true;
      try {
        const data = await postToggleDone(url);
        if (data && data.ok) {
          showCenterToast(data.message || "Updated.");

          const isDone = !!data.done;
          if (isDone) btn.classList.add("is-done");
          else btn.classList.remove("is-done");

          if (card) {
            if (isDone) card.classList.add("task-done");
            else card.classList.remove("task-done");
            ensureDoneBadge(card, isDone);
          }
        } else {
          showCenterToast("Action failed. Please try again.");
        }
      } catch (err) {
        showCenterToast("Network error. Please try again.");
      } finally {
        btn.disabled = false;
      }
    });
  });
});
