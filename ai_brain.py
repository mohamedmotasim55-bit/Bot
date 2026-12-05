import os, time, json, urllib.request, urllib.error

MODEL = ""
BAD = set()

def base_url():
    return "https://" + ".".join(["api", "groq", "com"]) + "/openai/v1"

def pick_model(k):
    global BAD
    try:
        req = urllib.request.Request(
            base_url() + "/models",
            headers={"Authorization": "Bearer " + k, "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            all_m = [m["id"] for m in json.loads(r.read().decode()).get("data", [])]
            skip = ["whisper", "guard", "tts", "embed", "vision", "orpheus", "playai"]
            ms = [m for m in all_m if m not in BAD and not any(x in m.lower() for x in skip)]
            if not ms:
                BAD.clear()
                time.sleep(30)
                ms = [m for m in all_m if not any(x in m.lower() for x in skip)]
            for p in ["llama-4", "gpt-oss-120b", "qwen", "deepseek", "gpt-oss-20b", "llama"]:
                for m in ms:
                    if p in m.lower():
                        print("Active AI Model:", m, flush=True)
                        return m
            if ms:
                print("Active AI Model:", ms[0], flush=True)
                return ms[0]
    except Exception as e:
        print("Models err:", e, flush=True)
    return "llama-3.1-8b-instant"

def groq(sp, up, t):
    global MODEL
    k = os.environ["GROQ_KEY"].strip()
    if not MODEL:
        MODEL = pick_model(k)
    payload = {
        "model": MODEL,
        "temperature": t,
        "max_tokens": 3000,
        "messages": [{"role": "system", "content": sp}, {"role": "user", "content": up}]
    }
    req = urllib.request.Request(
        base_url() + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": "Bearer " + k, "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        print("Groq HTTP", e.code, "on", MODEL, flush=True)
        BAD.add(MODEL)
        MODEL = ""
        time.sleep(25 if e.code == 429 else 3)
        return ""
    except Exception as e:
        print("Net wait:", e, flush=True)
        time.sleep(10)
        return ""
        
