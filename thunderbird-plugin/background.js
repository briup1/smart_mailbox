const DEFAULT_CONFIG = {
  agent_url: "http://localhost:8900",
  auto_move: true,
  folders: {
    shipping: "海运邮件",
    advertisement: "广告邮件",
    other: null,
  },
};

const MAX_HISTORY = 10;

async function getConfig() {
  const result = await browser.storage.local.get("config");
  return result.config || DEFAULT_CONFIG;
}

async function getHistory() {
  const result = await browser.storage.local.get("history");
  return result.history || [];
}

async function addToHistory(entry) {
  const history = await getHistory();
  history.unshift(entry);
  if (history.length > MAX_HISTORY) {
    history.length = MAX_HISTORY;
  }
  await browser.storage.local.set({ history });
}

async function findFolderId(folderName) {
  const accounts = await browser.accounts.list();
  for (const account of accounts) {
    const folder = findFolderInTree(account.folders, folderName);
    if (folder) return folder.id;
  }
  return null;
}

function findFolderInTree(folders, name) {
  for (const folder of folders) {
    if (folder.name === name) return folder;
    if (folder.subFolders && folder.subFolders.length > 0) {
      const found = findFolderInTree(folder.subFolders, name);
      if (found) return found;
    }
  }
  return null;
}

async function executeActions(messageId, actions, config) {
  for (const action of actions) {
    try {
      switch (action.type) {
        case "add_tag": {
          const msg = await browser.messages.get(messageId);
          const existingTags = msg.tags || [];
          if (!existingTags.includes(action.value)) {
            await browser.messages.update(messageId, {
              tags: [...existingTags, action.value],
            });
          }
          break;
        }
        case "move_to_folder": {
          if (!config.auto_move) break;
          const folderId = await findFolderId(action.value);
          if (folderId) {
            await browser.messages.move([messageId], folderId);
          } else {
            console.warn(
              `[Smart Mailbox] Folder not found: ${action.value}`
            );
          }
          break;
        }
        case "mark_read": {
          await browser.messages.update(messageId, { read: true });
          break;
        }
      }
    } catch (err) {
      console.error(
        `[Smart Mailbox] Failed to execute action ${action.type}:`,
        err
      );
    }
  }
}

async function classifyEmail(message) {
  const config = await getConfig();

  const full = await browser.messages.getFull(message.id);

  let body = "";
  if (full.parts) {
    body = extractTextFromParts(full.parts);
  } else if (full.body) {
    body = full.body;
  }

  const payload = {
    message_id: String(message.id),
    from: message.author || "",
    subject: message.subject || "",
    body: body,
    received_at: message.date || new Date().toISOString(),
  };

  try {
    const response = await fetch(`${config.agent_url}/api/classify`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal: AbortSignal.timeout(10000),
    });

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const result = await response.json();

    await addToHistory({
      message_id: payload.message_id,
      subject: payload.subject,
      from: payload.from,
      category: result.category,
      confidence: result.confidence,
      status: result.status,
      timestamp: new Date().toISOString(),
    });

    if (result.status === "success" && result.actions) {
      await executeActions(message.id, result.actions, config);
    }

    console.log(
      `[Smart Mailbox] Classified: ${payload.subject} -> ${result.category} (${result.confidence})`
    );
  } catch (err) {
    console.error("[Smart Mailbox] Classification failed:", err);
    await addToHistory({
      message_id: payload.message_id,
      subject: payload.subject,
      from: payload.from,
      category: null,
      confidence: 0,
      status: "error",
      error: err.message,
      timestamp: new Date().toISOString(),
    });
  }
}

function extractTextFromParts(parts) {
  let text = "";
  for (const part of parts) {
    if (part.contentType === "text/plain" && part.body) {
      text += part.body + "\n";
    } else if (part.contentType === "text/html" && part.body && !text) {
      text += part.body + "\n";
    }
    if (part.parts) {
      text += extractTextFromParts(part.parts);
    }
  }
  return text.trim();
}

browser.messages.onNewMailReceived.addListener((folder, messageList) => {
  (async () => {
    for (const message of messageList.messages) {
      await classifyEmail(message);
    }
  })();
});

console.log("[Smart Mailbox] Background script loaded");
