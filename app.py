import json
import logging
import os
from datetime import datetime
from flask import Flask, jsonify, render_template_string, request, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "degistir-bunu-rastgele-uzun-yazi-99")
ACCESS_KEY = os.environ.get("ACCESS_KEY", "gizli-kelime-123")
DATA_FILE = "/data/messages.json"

# Flask/Werkzeug erişim loglarını tamamen kapat
log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)


def load_messages():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_messages(msgs):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(msgs, f, ensure_ascii=False)


HTML_PAGE = """<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
  <meta name="apple-mobile-web-app-title" content="Notlar" />
  <title>Notlar</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    body { background: #0f0f0f; color: #f0f0f0; height: 100dvh; display: flex; flex-direction: column; overflow: hidden; }
    #login { display: flex; flex-direction: column; justify-content: center; align-items: center; height: 100%; gap: 12px; padding: 24px; }
    #login h2 { font-size: 18px; font-weight: 500; color: #aaa; margin-bottom: 4px; }
    #login input { padding: 14px 16px; border-radius: 12px; border: 1px solid #333; background: #1c1c1e; color: #fff; font-size: 16px; width: 100%; max-width: 280px; text-align: center; outline: none; }
    #login button { padding: 14px 24px; border-radius: 12px; border: none; background: #2b6cb0; color: #fff; font-size: 16px; font-weight: 600; cursor: pointer; width: 100%; max-width: 280px; }
    #err { color: #f56565; font-size: 14px; min-height: 20px; }
    #chat { display: none; flex-direction: column; height: 100%; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #1c1c1e; border-bottom: 1px solid #2c2c2e; }
    header span { font-weight: 600; font-size: 16px; }
    .btn-danger { background: #c53030; color: #fff; border: none; padding: 7px 12px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer; }
    #messages { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 10px; -webkit-overflow-scrolling: touch; }
    .msg { background: #1e1e20; border: 1px solid #2c2c2e; padding: 10px 14px; border-radius: 14px; max-width: 90%; align-self: flex-start; word-break: break-word; line-height: 1.4; font-size: 15px; }
    .time { font-size: 10px; color: #777; margin-top: 5px; text-align: right; }
    form { display: flex; gap: 8px; padding: 10px 12px 18px 12px; background: #1c1c1e; border-top: 1px solid #2c2c2e; }
    form input { flex: 1; padding: 12px 14px; border-radius: 22px; border: 1px solid #333; background: #0f0f0f; color: #fff; font-size: 16px; outline: none; }
    form button { padding: 0 18px; border-radius: 22px; border: none; background: #2b6cb0; color: #fff; font-size: 15px; font-weight: 600; cursor: pointer; }
  </style>
</head>
<body>
  <div id="login">
    <h2>Not Defteri</h2>
    <input type="password" id="keyInput" placeholder="Anahtar kelime" autocomplete="off" onkeypress="if(event.key==='Enter') login()" />
    <button onclick="login()">Giriş</button>
    <div id="err"></div>
  </div>

  <div id="chat">
    <header>
      <span>Notlar</span>
      <button class="btn-danger" onclick="clearAll()">Tümünü Sil</button>
    </header>
    <div id="messages"></div>
    <form onsubmit="sendMsg(event)">
      <input type="text" id="msgInput" placeholder="Bir şeyler yaz..." autocomplete="off" />
      <button type="submit">Gönder</button>
    </form>
  </div>

  <script>
    let pollTimer = null;

    async function checkSession() {
      const res = await fetch('/api/messages');
      if (res.ok) {
        showChat();
      }
    }

    function showChat() {
      document.getElementById('login').style.display = 'none';
      document.getElementById('chat').style.display = 'flex';
      loadMsgs();
      if (!pollTimer) pollTimer = setInterval(loadMsgs, 2500);
    }

    async function login() {
      const key = document.getElementById('keyInput').value;
      const err = document.getElementById('err');
      err.textContent = '';
      const res = await fetch('/api/login', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({key})
      });
      if (res.ok) {
        showChat();
      } else {
        err.textContent = 'Hatalı anahtar';
      }
    }

    async function loadMsgs() {
      const res = await fetch('/api/messages');
      if (res.status === 401) {
        location.reload();
        return;
      }
      if (!res.ok) return;
      const msgs = await res.json();
      const box = document.getElementById('messages');
      const atBottom = box.scrollHeight - box.scrollTop - box.clientHeight < 80;
      box.innerHTML = msgs.map(m =>
        `<div class="msg"><div>${escapeHtml(m.text)}</div><div class="time">${escapeHtml(m.time)}</div></div>`
      ).join('');
      if (atBottom) box.scrollTop = box.scrollHeight;
    }

    async function sendMsg(e) {
      e.preventDefault();
      const input = document.getElementById('msgInput');
      const text = input.value.trim();
      if (!text) return;
      input.value = '';
      await fetch('/api/messages', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({text})
      });
      loadMsgs();
    }

    async function clearAll() {
      if (!confirm('Tüm mesajlar kalıcı olarak silinecek. Emin misin?')) return;
      await fetch('/api/clear', {method: 'POST'});
      loadMsgs();
    }

    function escapeHtml(str) {
      return String(str).replace(/[&<>"']/g, m => ({
        '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'
      }[m]));
    }

    checkSession();
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    if data.get("key") == ACCESS_KEY:
        session["auth"] = True
        return jsonify({"ok": True})
    return jsonify({"ok": False}), 401


@app.route("/api/messages", methods=["GET", "POST"])
def messages():
    if not session.get("auth"):
        return jsonify({"error": "Yetkisiz"}), 401
    if request.method == "GET":
        return jsonify(load_messages())
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if text:
        msgs = load_messages()
        msgs.append({
            "text": text,
            "time": datetime.now().strftime("%H:%M")
        })
        save_messages(msgs)
    return jsonify({"ok": True})


@app.route("/api/clear", methods=["POST"])
def clear():
    if not session.get("auth"):
        return jsonify({"error": "Yetkisiz"}), 401
    save_messages([])
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)