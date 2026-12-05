import os, time, json, urllib.request, urllib.error

G_MODS = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"]
G_IDX = 0
Q_MODS = ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "llama-3.1-8b-instant"]
Q_IDX = 0

def ask_gemini(sp, up, t):
    global G_IDX
    k = os.environ.get("GEMINI_KEY", "").strip()
    if not k:
        return ""
    m = G_MODS[G_IDX % len(G_MODS)]
    url = f"https://googleapis.com{m}:generateContent?key={k}"
    payload = {
        "systemInstruction": {"parts": [{"text": sp}]},
        "contents": [{"parts": [{"text": up}]}],
        "generationConfig": {"temperature": t, "maxOutputTokens": 4000}
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            data = json.loads(r.read().decode())
            print("Gemini Brain OK:", m, flush=True)
            time.sleep(3)
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as e:
        print("Gemini Wait HTTP", e.code, "on", m, flush=True)
        G_IDX += 1
        time.sleep(5)
        return ""
    except Exception as e:
        print("Gemini Net:", e, flush=True)
        return ""

def ask_groq(sp, up, t):
    global Q_IDX
    k = os.environ.get("GROQ_KEY", "").strip()
    if not k:
        return ""
    m = Q_MODS[Q_IDX % len(Q_MODS)]
    url = "https://" + ".".join(["api", "groq", "com"]) + "/openai/v1/chat/completions"
    payload = {
        "model": m,
        "temperature": t,
        "max_tokens": 2500,
        "messages": [{"role": "system", "content": sp}, {"role": "user", "content": up}]
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            res = json.loads(r.read().decode())["choices"][0]["message"]["content"]
            print("Groq Backup OK:", m, flush=True)
            time.sleep(15)
            return res
    except urllib.error.HTTPError as e:
        print("Groq Wait HTTP", e.code, "on", m, flush=True)
        Q_IDX += 1
        time.sleep(20)
        return ""
    except Exception:
        return ""

def groq(sp, up, t):
    res = ask_gemini(sp, up, t)
    if res:
        return res
    return ask_groq(sp, up, t)
    
