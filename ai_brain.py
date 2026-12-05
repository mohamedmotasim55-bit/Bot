import os, time, json, urllib.request, urllib.error

MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant", "gemma2-9b-it"]
IDX = 0

def api_url():
    return "https://" + ".".join(["api", "groq", "com"]) + "/openai/v1/chat/completions"

def groq(sp, up, t):
    global IDX
    k = os.environ["GROQ_KEY"].strip()
    m = MODELS[IDX % len(MODELS)]
    payload = {
        "model": m,
        "temperature": t,
        "max_tokens": 3000,
        "messages": [{"role": "system", "content": sp}, {"role": "user", "content": up}]
    }
    req = urllib.request.Request(
        api_url(),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            print("AI Brain OK:", m, flush=True)
            return json.loads(r.read().decode())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        print("Groq Wait HTTP", e.code, "on", m, flush=True)
        IDX += 1
        time.sleep(35)
        return ""
    except Exception as e:
        print("Net Wait:", e, flush=True)
        time.sleep(15)
        return ""
        
