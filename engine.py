import os, subprocess, shutil, time, re, json, glob
import urllib.request, urllib.error

MT5_EXE = r"C:\MT5\terminal64.exe"
META_EXE = r"C:\MT5\metaeditor64.exe"
EXP_DIR = r"C:\MT5\MQL5\Experts"
ACTIVE_MODEL = ""

def setup_mt5():
    if not os.path.exists(MT5_EXE):
        exe = os.path.abspath("mt5setup.exe")
        os.makedirs(r"C:\MT5", exist_ok=True)
        cmds = [
            [exe, "/auto", r"/path:C:\MT5"],
            [exe, "/auto"],
            [exe, "/S", r"/D=C:\MT5"]
        ]
        for c in cmds:
            if not os.path.exists(MT5_EXE):
                subprocess.run(c, check=False)
        if not os.path.exists(MT5_EXE):
            fs = glob.glob(r"C:\**\terminal64.exe", recursive=True)
            if not fs:
                raise RuntimeError("MT5 install failed")
            shutil.copytree(os.path.dirname(fs[0]), r"C:\MT5", dirs_exist_ok=True)
    os.makedirs(EXP_DIR, exist_ok=True)
    if not os.path.exists("Best_GoldHFT.mq5"):
        shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
    defaults = [
        ("difficulty_level.txt", "1"),
        ("best_profit.txt", "20.0"),
        ("best_score.txt", "-999999.0"),
        ("wins_in_lvl.txt", "0"),
        ("history_log.txt", "=== EVOLUTION LOG ===\n"),
        ("BOT_DETAILS.txt", "Initializing...\n"),
        ("lessons_learned.txt", "=== LESSONS ===\n")
    ]
    for fn, val in defaults:
        if not os.path.exists(fn):
            open(fn, "w", encoding="utf-8").write(val)

def api_base():
    return "https://" + ".".join(["api", "groq", "com"]) + "/openai/v1"

def get_model(key):
    try:
        req = urllib.request.Request(
            api_base() + "/models",
            headers={"Authorization": "Bearer " + key, "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as r:
            ms = [m["id"] for m in json.loads(r.read().decode()).get("data", [])]
            prefs = ["llama-3.3-70b", "llama-4", "qwen", "deepseek", "gpt-oss", "llama"]
            for p in prefs:
                for m in ms:
                    ml = m.lower()
                    if p in ml and not any(x in ml for x in ["whisper", "guard", "tts"]):
                        print(f"Model: {m}", flush=True)
                        return m
            if ms:
                return ms[0]
    except Exception as e:
        print("Models check:", e, flush=True)
    return "llama-3.3-70b-versatile"

def call_groq(sp, up, temp):
    global ACTIVE_MODEL
    key = os.environ["GROQ_KEY"].strip()
    if not ACTIVE_MODEL:
        ACTIVE_MODEL = get_model(key)
    body = json.dumps({
        "model": ACTIVE_MODEL,
        "temperature": temp,
        "max_tokens": 8000,
        "messages": [
            {"role": "system", "content": sp},
            {"role": "user", "content": up}
        ]
    }).encode("utf-8")
    req = urllib.request.Request(
        api_base() + "/chat/completions",
        data=body,
        headers={
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=75) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        print(f"Groq HTTP {e.code}: {e.read().decode('utf-8', 'ignore')}", flush=True)
        ACTIVE_MODEL = ""
        time.sleep(10)
        return ""
    except Exception as e:
        print("Groq wait:", e, flush=True)
        time.sleep(10)
        return ""

def read_file_auto(path):
    if not os.path.exists(path):
        return ""
    raw = open(path, "rb").read()
    enc = "utf-16" if b"\x00" in raw else "utf-8"
    return raw.decode(enc, errors="ignore")

def sandbox_compile():
    mq_dst = os.path.join(EXP_DIR, "GoldHFT.mq5")
    log_dst = os.path.join(EXP_DIR, "GoldHFT.log")
    for att in range(3):
        shutil.copy("GoldHFT.mq5", mq_dst)
        subprocess.run([META_EXE, f"/compile:{mq_dst}", "/log"])
        lt = read_file_auto(log_dst)
        if "0 errors" in lt:
            return True
        print(f"Fix attempt {att+1}/3...", flush=True)
        code = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        fixed = call_groq(
            "Fix MQL5 compiler errors. Return ONLY raw valid MQL5 code without markdown.",
            f"Errors:\n{lt[-1500:]}\nCode:\n{code}",
            0.2
        )
        fixed = re.sub(r"```mql5|```cpp|```", "", fixed).strip()
        if len(fixed) > 250:
            open("GoldHFT.mq5", "w", encoding="utf-8").write(fixed)
    return False

def save_best(lvl, prof, tr, wr, dd, notes):
    shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
    ex5 = os.path.join(EXP_DIR, "GoldHFT.ex5")
    if os.path.exists(ex5):
        shutil.copy(ex5, "Best_GoldHFT.ex5")
    txt = (
        f"Level: {lvl} | Deposit: 10 USD | Record Profit: {prof} USD\n"
        f"Trades: {tr} | WinRate: {wr}% | Drawdown: {dd}%\n"
        f"Strategy Notes:\n{notes}\n"
    )
    open("BOT_DETAILS.txt", "w", encoding="utf-8").write(txt)

def push_git(msg):
    all_f = [
        "GoldHFT.mq5", "Best_GoldHFT.mq5", "Best_GoldHFT.ex5",
        "difficulty_level.txt", "best_profit.txt", "best_score.txt",
        "wins_in_lvl.txt", "history_log.txt", "BOT_DETAILS.txt",
        "lessons_learned.txt"
    ]
    fs = [f for f in all_f if os.path.exists(f)]
    subprocess.run(["git", "add"] + fs)
    subprocess.run(["git", "commit", "-m", msg])
    subprocess.run(["git", "push"])

def main():
    setup_mt5()
    subprocess.run(["git", "config", "--global", "user.name", "Quant Council"])
    subprocess.run(["git", "config", "--global", "user.email", "ai@quant.local"])
    lvls = {
        1: ("2026.07.01", "2026.08.01", "20", "10", "Lvl1 July 20pt"),
        2: ("2026.08.01", "2026.09.01", "25", "25", "Lvl2 Aug 25pt"),
        3: ("2026.09.01", "2026.10.01", "30", "40", "Lvl3 Sep 30pt"),
        4: ("2026.10.01", "2026.11.01", "35", "60", "Lvl4 Oct 35pt"),
        5: ("2026.11.01", "2026.12.01", "40", "80", "Lvl5 Nov 40pt"),
        6: ("2026.07.01", "2026.12.01", "45", "100", "Lvl6 5Mo 45pt")
    }
    t0 = time.time()
    i = 0
    while (time.time() - t0) < 19800:
        i += 1
        mins = round((time.time() - t0) / 60, 1)
        lvl = min(6, int(open("difficulty_level.txt").read().strip()))
        f_dt, t_dt, sp, lat, desc = lvls[lvl]
        bp = float(open("best_profit.txt").read().strip())
        bs = float(open("best_score.txt").read().strip())
        wins = int(open("wins_in_lvl.txt").read().strip())
        goal = round(bp * 1.5, 2)
        print(f"=== Cycle {i} ({mins}/330m) | {desc} | Best:{bp} USD | Goal:{goal} USD ===", flush=True)

        if not sandbox_compile():
            shutil.copy("Best_GoldHFT.mq5", "GoldHFT.mq5")
            continue
        if not os.path.exists("Best_GoldHFT.ex5"):
            save_best(lvl, bp, 0, 0.0, 0.0, "Baseline")

        rep_path = r"C:\MT5\report.htm"
        if os.path.exists(rep_path):
            os.remove(rep_path)

        ini = open("tester.ini", encoding="utf-8").read()
        reps = [
            ("MT5_LOGIN_PLACEHOLDER", os.environ["MT5_LOGIN"].strip()),
            ("MT5_PASSWORD_PLACEHOLDER", os.environ["MT5_PASSWORD"].strip()),
            ("MT5_SERVER_PLACEHOLDER", os.environ["MT5_SERVER"].strip()),
            ("FROM_DATE_PLACEHOLDER", f_dt),
            ("TO_DATE_PLACEHOLDER", t_dt),
            ("SPREAD_PLACEHOLDER", sp),
            ("LATENCY_PLACEHOLDER", lat)
        ]
        for k, v in reps:
            ini = ini.replace(k, v)
        open(r"C:\MT5\tester.ini", "w", encoding="ascii").write(ini)
        subprocess.run([MT5_EXE, "/portable", r"/config:C:\MT5\tester.ini"])

        rep = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", read_file_auto(rep_path)))
        mp = re.search(r"Total Net Profit\s*([-\d\.,]+)", rep)
        prof = float(mp.group(1).replace(",", "")) if mp else -999999.0
        mt = re.search(r"Total Trades\s*(\d+)", rep)
        tr = int(mt.group(1)) if mt else 0
        mw = re.search(r"Profit Trades[^\(]*\(([\d\.]+)%", rep)
        wr = float(mw.group(1)) if mw else 0.0
        md = re.search(r"Drawdown[^\(]*\(([\d\.]+)%", rep)
        dd = float(md.group(1)) if md else 50.0
        score = prof if (tr == 0 or prof <= 0) else (prof * (wr / 100.0) * (min(tr, 1000) / 50.0)) / max(dd, 3.0)

        print(f"Profit:{prof} USD | Trades:{tr} | WR:{wr}% | DD:{dd}% | Score:{round(score, 2)}", flush=True)
        with open("history_log.txt", "a", encoding="utf-8") as hf:
            hf.write(f"\n[C{i}|L{lvl}|P:{prof}|T:{tr}|W:{wr}%|DD:{dd}%|S:{round(score,2)}] {rep[:2000]}\n")

        lessons = open("lessons_learned.txt", encoding="utf-8").read()[-1800:]
        code = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        bc = open("Best_GoldHFT.mq5", encoding="utf-8", errors="ignore").read()

        if tr == 0 or not rep.strip():
            plan = "0 trades! Build 4 fast XAUUSD M1 entry engines (Tick Velocity, Breakout, Liquidity Sweep, News Spike) compounding from 10 USD."
            base = bc
        else:
            st = "NEW_RECORD" if (prof > bp and score > bs) else "FAILED_TO_BEAT_RECORD"
            analysis = call_groq(
                "Elite Gold Quant Analyst. Push net profit infinitely higher from 10 USD deposit across all regimes. End with 'LESSON:' + 1 sentence.",
                f"Status:{st} | Env:{desc} | Profit:{prof} USD (Best:{bp}, Goal:{goal}) | Trades:{tr} | WR:{wr}% | DD:{dd}%\nLessons:\n{lessons}\nReport:{rep[:1500]}",
                0.75
            )
            if not analysis:
                continue
            if "LESSON:" in analysis:
                with open("lessons_learned.txt", "a", encoding="utf-8") as lf:
                    lf.write(analysis.split("LESSON:")[-1].strip()[:220] + "\n")
            plan = analysis
    if not analysis:                 continue             if "LESSON:" in analysis:                 with open("lessons_learned.txt", "a", encoding="utf-8") as lf:                     lf.write(analysis.split("LESSON:")[-1].strip()[:220] + "\n")             plan = analysis يُرجى استخدام الرمز البرمجي بحذر. if prof > bp and tr >= 30: bp = prof wins += 1 open("best_profit.txt", "w").write(str(bp)) open("best_score.txt", "w").write(str(max(bs, score))) open("wins_in_lvl.txt", "w").write(str(wins)) save_best(lvl, prof, tr, wr, dd, plan[:1000]) print(f"NEW RECORD: {bp} USD! ({wins}/2)", flush=True) base = code if wins >= 2 and lvl < 6: lvl += 1 open("difficulty_level.txt", "w").write(str(lvl)) open("wins_in_lvl.txt", "w").write("0") open("best_score.txt", "w").write("-999999.0") print(f"ESCALATING -> Level {lvl}!", flush=True) else: base = bc nc = call_groq( "Master MQL5 Architect. 100% FREEDOM to invent and merge multi-regime XAUUSD strategies compounding from 10 USD. Output ONLY raw valid MQL5 code (#property strict) with IndicatorRelease(). NO markdown.", f"LESSONS:\n{lessons}\nPLAN:\n{plan}\nCODE:\n{base}", 0.92 ) nc = re.sub(r"mql5|cpp|```", "", nc).strip() if len(nc) > 250: open("GoldHFT.mq5", "w", encoding="utf-8").write(nc) print("Upgraded GoldHFT.mq5!", flush=True) if i % 5 == 0: push_git(f"Cycle {i} [Lvl {lvl} | Best: {bp} USD]") time.sleep(3) push_git(f"6h Session Complete [Lvl {lvl} | Best: {bp} USD]") if name == "main": main()
