import os, subprocess, shutil, time, re, json, urllib.request, glob

def setup_mt5():
    if not os.path.exists(r"C:\MT5\terminal64.exe"):
        exe = os.path.abspath("mt5setup.exe")
        if not os.path.exists(exe):
            raise RuntimeError("mt5setup.exe not found in repository!")
        
        os.makedirs(r"C:\MT5", exist_ok=True)
        subprocess.run([exe, "/auto", r"/path:C:\MT5"], check=False)
        if not os.path.exists(r"C:\MT5\terminal64.exe"):
            subprocess.run([exe, "/auto"], check=False)
        if not os.path.exists(r"C:\MT5\terminal64.exe"):
            subprocess.run([exe, "/S", r"/D=C:\MT5"], check=False)

        if not os.path.exists(r"C:\MT5\terminal64.exe"):
            files = glob.glob(r"C:\**\terminal64.exe", recursive=True)
            if not files:
                raise RuntimeError("MT5 installation did not produce terminal64.exe")
            mt5_dir = os.path.dirname(files[0])
            shutil.copytree(mt5_dir, r"C:\MT5", dirs_exist_ok=True)

    os.makedirs(r"C:\MT5\MQL5\Experts", exist_ok=True)
    if not os.path.exists("Best_GoldHFT.mq5"):
        shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
    if not os.path.exists("difficulty_level.txt"):
        open("difficulty_level.txt", "w").write("1")
    if not os.path.exists("best_profit.txt"):
        open("best_profit.txt", "w").write("15.0")
    if not os.path.exists("history_log.txt"):
        open("history_log.txt", "w").write("=== INSTITUTION LOG ===\n")

def call_groq(sys_p, usr_p, temp):
    # بناء الرابط برمجياً لمنع المتصفح من اختصاره عند النسخ
    url = "https://" + "https://groq.com" + "/openai/v1/chat/completions"
    payload = {
        "model": "llama-3.3-70b-versatile",
        "temperature": temp,
        "max_tokens": 8000,
        "messages": [
            {"role": "system", "content": sys_p},
            {"role": "user", "content": usr_p}
        ]
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + os.environ["GROQ_KEY"],
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

def main():
    setup_mt5()
    subprocess.run(["git", "config", "--global", "user.name", "Quant AI"])
    subprocess.run(["git", "config", "--global", "user.email", "ai@quant.local"])

    levels = {
        1: {"From": "2026.07.01", "To": "2026.08.01", "Sp": "20", "Lat": "10", "Goal": 30.0, "D": "Lvl 1: July 2026 Real Ticks (20pt Spread)"},
        2: {"From": "2026.08.01", "To": "2026.09.01", "Sp": "25", "Lat": "25", "Goal": 50.0, "D": "Lvl 2: Aug 2026 Real Ticks (25pt Spread)"},
        3: {"From": "2026.09.01", "To": "2026.10.01", "Sp": "30", "Lat": "40", "Goal": 80.0, "D": "Lvl 3: Sep 2026 Real Ticks (30pt Spread)"},
        4: {"From": "2026.10.01", "To": "2026.11.01", "Sp": "35", "Lat": "60", "Goal": 120.0, "D": "Lvl 4: Oct 2026 Real Ticks (35pt Spread)"},
        5: {"From": "2026.11.01", "To": "2026.12.01", "Sp": "40", "Lat": "80", "Goal": 200.0, "D": "Lvl 5: Nov 2026 Real Ticks (40pt Spread)"},
        6: {"From": "2026.07.01", "To": "2026.12.01", "Sp": "45", "Lat": "100", "Goal": 500.0, "D": "Lvl 6: Full 5-Month Gauntlet (45pt Spread)"}
    }

    for i in range(1, 41):
        lvl = int(open("difficulty_level.txt").read().strip())
        if lvl > 6:
            lvl = 6
        c = levels[lvl]
        best_p = float(open("best_profit.txt").read().strip())

        print(f"=== Cycle {i} | {c['D']} ===", flush=True)
        shutil.copy("GoldHFT.mq5", r"C:\MT5\MQL5\Experts\GoldHFT.mq5")
        subprocess.run([r"C:\MT5\metaeditor64.exe", r"/compile:C:\MT5\MQL5\Experts\GoldHFT.mq5", "/log"])

        log_txt = ""
        if os.path.exists(r"C:\MT5\MQL5\Experts\GoldHFT.log"):
            log_txt = open(r"C:\MT5\MQL5\Experts\GoldHFT.log", encoding="utf-16", errors="ignore").read()

        code = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        best_code = open("Best_GoldHFT.mq5", encoding="utf-8", errors="ignore").read()

        if "0 errors" in log_txt:
            print("Compile OK! Running Real-Tick Backtest...", flush=True)
            if os.path.exists(r"C:\MT5\report.htm"):
                os.remove(r"C:\MT5\report.htm")

            ini = open("tester.ini", encoding="utf-8").read()
            ini = ini.replace("MT5_LOGIN_PLACEHOLDER", os.environ["MT5_LOGIN"])
            ini = ini.replace("MT5_PASSWORD_PLACEHOLDER", os.environ["MT5_PASSWORD"])
            ini = ini.replace("MT5_SERVER_PLACEHOLDER", os.environ["MT5_SERVER"])
            ini = ini.replace("FROM_DATE_PLACEHOLDER", c["From"])
            ini = ini.replace("TO_DATE_PLACEHOLDER", c["To"])
            ini = ini.replace("SPREAD_PLACEHOLDER", c["Sp"])
            ini = ini.replace("LATENCY_PLACEHOLDER", c["Lat"])
            open(r"C:\MT5\tester.ini", "w", encoding="ascii").write(ini)

            subprocess.run([r"C:\MT5\terminal64.exe", "/portable", r"/config:C:\MT5\tester.ini"])

            rep = ""
            if os.path.exists(r"C:\MT5\report.htm"):
                raw_rep = open(r"C:\MT5\report.htm", encoding="utf-16", errors="ignore").read()
                rep = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw_rep))

            prof = -999999.0
            m = re.search(r"Total Net Profit\s*([-\d\.,]+)", rep)
            if m:
                prof = float(m.group(1).replace(",", ""))

            print(f"Backtest Done | Net Profit: {prof} USD", flush=True)
            short_rep = rep[:3500]
            with open("history_log.txt", "a", encoding="utf-8") as hf:
                hf.write(f"\n[Cycle {i} | Lvl {lvl} | Profit: {prof}] {short_rep}\n")

            if re.search(r"Total Trades\s*0\b", rep) or not rep.strip():
                direction = "0 trades on real ticks! Invent a brand new ultra-fast tick-level entry mechanism for XAUUSD."
                base = best_code
            elif prof >= c["Goal"] and lvl < 6:
                nl = lvl + 1
                open("difficulty_level.txt", "w").write(str(nl))
                open("best_profit.txt", "w").write("15.0")
                shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
                direction = f"PROMOTED! Crushed {c['D']} with {prof} USD. Now conquer {levels[nl]['D']} with new adaptive entry systems."
                base = code
            elif prof > best_p:
                open("best_profit.txt", "w").write(str(prof))
                shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
                direction = f"NEW RECORD ({prof} USD)! Push creative freedom further to reach {c['Goal']} USD from 10 USD deposit."
                base = code
            else:
                direction = f"Scored {prof} USD (below record {best_p}). Revert to best code and invent completely new entry systems."
                base = best_code

            sys_p = "You are an UNCONSTRAINED Quant Institution and Master MQL5 Architect. 100% FREEDOM to invent custom math, tick-velocity scalpers, news-spike harvesters, and dynamic compounding from fixed 10 USD deposit. Output ONLY raw valid MQL5 code (#property strict) with IndicatorRelease(). NO markdown backticks, NO text."
            usr_p = f"ENV: {c['D']} | DIR: {direction} | REPORT: {short_rep} | CODE: {base}"
        else:
            print("Compile Error! Sending to Groq for self-repair...", flush=True)
            sys_p = "Fix MQL5 compiler errors. Return ONLY raw valid MQL5 code without markdown or text."
            usr_p = f"Errors: {log_txt} | Code: {code}"

        try:
            nc = call_groq(sys_p, usr_p, 0.95)
            nc = re.sub(r"```mql5|```cpp|```", "", nc).strip()
            if len(nc) > 200:
                open("GoldHFT.mq5", "w", encoding="utf-8").write(nc)
                print("Groq AI evolved GoldHFT.mq5 successfully!", flush=True)
        except Exception as e:
            print("Groq wait:", e, flush=True)
            time.sleep(20)

        if i % 5 == 0:
            subprocess.run(["git", "add", "GoldHFT.mq5", "Best_GoldHFT.mq5", "difficulty_level.txt", "best_profit.txt", "history_log.txt"])
            subprocess.run(["git", "commit", "-m", f"Evolution Cycle {i} [Lvl {lvl}]"])
            subprocess.run(["git", "push"])

        time.sleep(5)

    subprocess.run(["git", "add", "GoldHFT.mq5", "Best_GoldHFT.mq5", "difficulty_level.txt", "best_profit.txt", "history_log.txt"])
    subprocess.run(["git", "commit", "-m", f"Session Complete [Lvl {lvl}]"])
    subprocess.run(["git", "push"])

if __name__ == "__main__":
    main()
                
