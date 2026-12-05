import os, time, json, urllib.request, urllib.error

MODEL = ""
BAD = set()

def api_url():
    return "https://" + ".".join(["api", "groq", "com"]) + "/openai/v1"

def pick_model(k):
    global BAD
    try:
        req = urllib.request.Request(
            api_url() + "/models",
            headers={"Authorization": "Bearer " + k, "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            all_m = [m["id"] for m in json.loads(r.read().decode()).get("data", [])]
            skip = ["whisper", "guard", "tts", "embed", "vision"]
            ms = [m for m in all_m if m not in BAD and not any(x in m.lower() for x in skip)]
            if not ms:
                print("Cooling 65s...", flush=True)
                BAD.clear()
                time.sleep(65)
                ms = all_m
            for p in ["llama-3.1-8b", "llama-3.3-70b", "llama-4", "gemma", "mixtral", "llama"]:
                for m in ms:
                    if p in m.lower():
                        print("Model:", m, flush=True)
                        return m
            if ms:
                return ms[0]
    except Exception as e:
        print("Model check:", e, flush=True)
    return "llama-3.1-8b-instant"

def groq(sp, up, t):
    global MODEL
    k = os.environ["GROQ_KEY"].strip()
    if not MODEL:
        MODEL = pick_model(k)
    payload = {
        "model": MODEL,
        "temperature": t,
        "max_tokens": 3500,
        "messages": [{"role": "system", "content": sp}, {"role": "user", "content": up}]
    }
    req = urllib.request.Request(
        api_url() + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        print("Groq HTTP", e.code, "on", MODEL, flush=True)
        if e.code in (400, 404, 429):
            BAD.add(MODEL)
        MODEL = ""
        time.sleep(5)
        return ""
    except Exception as e:
        print("Groq wait:", e, flush=True)
        time.sleep(10)
        return ""
      
