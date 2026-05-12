async function checkHealth() {
  const badge = document.getElementById("statusBadge");
  try {
    const result = await browser.storage.local.get("config");
    const config = result.config || { agent_url: "http://localhost:8900" };
    const response = await fetch(`${config.agent_url}/api/health`, {
      signal: AbortSignal.timeout(3000),
    });
    const data = await response.json();
    badge.textContent = `已连接 (${data.skills_loaded} Skills)`;
    badge.className = "status-badge connected";
  } catch {
    badge.textContent = "未连接";
    badge.className = "status-badge disconnected";
  }
}

async function loadHistory() {
  const result = await browser.storage.local.get("history");
  const history = result.history || [];
  const container = document.getElementById("historyList");

  if (history.length === 0) {
    container.innerHTML = '<div class="empty">暂无处理记录</div>';
    return;
  }

  container.innerHTML = history
    .map((item) => {
      const categoryLabel = getCategoryLabel(item.category, item.status);
      const categoryClass = item.status === "error" ? "error" : item.category || "other";
      return `
        <div class="history-item">
          <div class="history-subject">${escapeHtml(item.subject || "(无主题)")}</div>
          <div class="history-meta">
            <span class="category-tag ${categoryClass}">${categoryLabel}</span>
            <span>${item.confidence ? (item.confidence * 100).toFixed(0) + "%" : ""}</span>
            <span>${formatTime(item.timestamp)}</span>
          </div>
        </div>
      `;
    })
    .join("");
}

function getCategoryLabel(category, status) {
  if (status === "error") return "处理失败";
  const map = {
    shipping: "海运",
    advertisement: "广告",
    other: "其他",
  };
  return map[category] || "未知";
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

function formatTime(timestamp) {
  if (!timestamp) return "";
  const date = new Date(timestamp);
  return `${date.getHours().toString().padStart(2, "0")}:${date.getMinutes().toString().padStart(2, "0")}`;
}

checkHealth();
loadHistory();
