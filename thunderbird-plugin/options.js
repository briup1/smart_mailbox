const DEFAULT_CONFIG = {
  agent_url: "http://localhost:8900",
  auto_move: true,
  folders: {
    shipping: "海运邮件",
    advertisement: "广告邮件",
    other: null,
  },
};

async function loadConfig() {
  const result = await browser.storage.local.get("config");
  const config = result.config || DEFAULT_CONFIG;

  document.getElementById("agentUrl").value = config.agent_url || DEFAULT_CONFIG.agent_url;
  document.getElementById("autoMove").checked = config.auto_move !== false;
  document.getElementById("folderShipping").value = config.folders?.shipping || "海运邮件";
  document.getElementById("folderAd").value = config.folders?.advertisement || "广告邮件";
}

async function saveConfig() {
  const config = {
    agent_url: document.getElementById("agentUrl").value.trim(),
    auto_move: document.getElementById("autoMove").checked,
    folders: {
      shipping: document.getElementById("folderShipping").value.trim() || null,
      advertisement: document.getElementById("folderAd").value.trim() || null,
      other: null,
    },
  };

  await browser.storage.local.set({ config });
  showStatus("设置已保存", "success");
}

async function testConnection() {
  const url = document.getElementById("agentUrl").value.trim();
  try {
    const response = await fetch(`${url}/api/health`, {
      signal: AbortSignal.timeout(5000),
    });
    const data = await response.json();
    showStatus(
      `连接成功！版本: ${data.version}, Skills: ${data.skills_loaded}, API: ${data.api_status}`,
      "success"
    );
  } catch (err) {
    showStatus(`连接失败: ${err.message}`, "error");
  }
}

function showStatus(message, type) {
  const el = document.getElementById("status");
  el.textContent = message;
  el.className = `status ${type}`;
  setTimeout(() => {
    el.className = "status";
  }, 5000);
}

document.getElementById("saveBtn").addEventListener("click", saveConfig);
document.getElementById("testBtn").addEventListener("click", testConnection);

loadConfig();
