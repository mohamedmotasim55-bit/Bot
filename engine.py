import os, subprocess, shutil, time, re, glob
from ai_brain import groq

MT5 = r"C:\MT5\terminal64.exe"
META = r"C:\MT5\metaeditor64.exe"
EXP = r"C:\MT5\MQL5\Experts"

BASE_MQ5 = """#property strict
#include <Trade\\Trade.mqh>
CTrade tr;
void OnTick(){
 if(PositionsTotal()<2){
  double a=SymbolInfoDouble(_Symbol,SYMBOL_ASK),b=SymbolInfoDouble(_Symbol,SYMBOL_BID);
  int h1=iMA(_Symbol,PERIOD_M1,5,0,MODE_EMA,PRICE_CLOSE),h2=iMA(_Symbol,PERIOD_M1,13,0,MODE_EMA,PRICE_CLOSE);
  double f[],s[];ArraySetAsSeries(f,true);ArraySetAsSeries(s,true);
  CopyBuffer(h1,0,0,2,f);CopyBuffer(h2,0,0,2,s);IndicatorRelease(h1);IndicatorRelease(h2);
  if(f[0]>s[0]&&f[1]<=s[1])tr.Buy(0.01,_Symbol,a,a-100*_Point,a+150*_Point);
  if(f[0]<s[0]&&f[1]>=s[1])tr.Sell(0.01,_Symbol,b,b+100*_Point,b-150*_Point);
 }
}"""

def setup():
    if not os.path.exists(MT5):
        exe = os.path.abspath("mt5setup.exe")
        os.makedirs(r"C:\MT5", exist_ok=True)
        for c in [[exe, "/auto", r"/path:C:\MT5"], [exe, "/auto"], [exe, "/S", r"/D=C:\MT5"]]:
            if not os.path.exists(MT5): subprocess.run(c, check=False)
        if not os.path.exists(MT5):
            fs = glob.glob(r"C:\**\terminal64.exe", recursive=True)
            shutil.copytree(os.path.dirname(fs[0]), r"C:\MT5", dirs_exist_ok=True)
    os.makedirs(EXP, exist_ok=True)
    if not os.path.exists("Best_GoldHFT.mq5"): open("Best_GoldHFT.mq5", "w").write(BASE_MQ5)
    for fn, v in [("difficulty_level.txt","1"),("best_profit.txt","10.0"),("best_score.txt","-999999.0"),("wins_in_lvl.txt","0"),("history_log.txt","=== LOG ===\n"),("BOT_DETAILS.txt","Init\n"),("lessons_learned.txt","=== LESSONS ===\n")]:
        if not os.path.exists(fn): open(fn, "w", encoding="utf-8").write(v)

def read_auto(p):
    if not os.path.exists(p): return ""
    raw = open(p, "rb").read()
    return raw.decode("utf-16" if b"\x00" in raw else "utf-8", errors="ignore")

def compile_box():
    mq, lg = os.path.join(EXP, "GoldHFT.mq5"), os.path.join(EXP, "GoldHFT.log")
    for a in range(3):
        shutil.copy("GoldHFT.mq5", mq)
        subprocess.run([META, "/compile:" + mq, "/log"])
        lt = read_auto(lg)
        if "0 errors" in lt: return True
        cd = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        fx = re.sub(r"```mql5|```cpp|```", "", groq("Fix MQL5 errors. Return ONLY raw valid MQL5 code.", f"Errors:\n{lt[-1200:]}\nCode:\n{cd}", 0.2)).strip()
        if len(fx) > 250: open("GoldHFT.mq5", "w", encoding="utf-8").write(fx)
    open("GoldHFT.mq5", "w", encoding="utf-8").write(BASE_MQ5)
    shutil.copy("GoldHFT.mq5", mq)
    subprocess.run([META, "/compile:" + mq, "/log"])
    return "0 errors" in read_auto(lg)

def save_best(lvl, prof, tr, wr, dd, notes):
    shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
    if os.path.exists(os.path.join(EXP, "GoldHFT.ex5")): shutil.copy(os.path.join(EXP, "GoldHFT.ex5"), "Best_GoldHFT.ex5")
    open("BOT_DETAILS.txt", "w", encoding="utf-8").write(f"Level:{lvl} | Profit:{prof} USD | Trades:{tr} | WR:{wr}% | DD:{dd}%\n{notes}\n")

def push_git(m):
    fs = [f for f in ["GoldHFT.mq5","Best_GoldHFT.mq5","Best_GoldHFT.ex5","difficulty_level.txt","best_profit.txt","best_score.txt","wins_in_lvl.txt","history_log.txt","BOT_DETAILS.txt","lessons_learned.txt"] if os.path.exists(f)]
    subprocess.run(["git", "add"] + fs); subprocess.run(["git", "commit", "-m", m]); subprocess.run(["git", "push"])

def main():
    setup()
    login = os.environ.get("MT5_LOGIN", "").strip()
    pwd = os.environ.get("MT5_PASSWORD", "").strip()
    srv = os.environ.get("MT5_SERVER", "").strip()
    print(f"Account Check -> Login:{login} | Server:{srv} | PassLen:{len(pwd)}", flush=True)
    subprocess.run(["git", "config", "--global", "user.name", "Quant Council"])
    subprocess.run(["git", "config", "--global", "user.email", "ai@quant.local"])
    lvls = {
        1:("2026.11.15","2026.12.01","20","10","Lvl1 Nov-W3 20pt"),
        2:("2026.11.01","2026.12.01","25","25","Lvl2 Nov-Full 25pt"),
        3:("2026.10.15","2026.12.01","30","40","Lvl3 Oct-Nov 30pt"),
        4:("2026.10.01","2026.12.01","35","60","Lvl4 2-Months 35pt"),
        5:("2026.09.01","2026.12.01","40","80","Lvl5 3-Months 40pt"),
        6:("2026.08.01","2026.12.01","45","100","Lvl6 4-Months 45pt")
    }
    symbols = ["XAUUSD", "GOLD", "XAUUSDm", "XAUUSD.a", "XAUUSD.r"]
    sym_idx = 0
    t0, i = time.time(), 0
    while (time.time() - t0) < 19800:
        i += 1
        lvl = min(6, int(open("difficulty_level.txt").read().strip()))
        f_dt, t_dt, sp, lat, desc = lvls[lvl]
        bp, bs, wins = float(open("best_profit.txt").read().strip()), float(open("best_score.txt").read().strip()), int(open("wins_in_lvl.txt").read().strip())
        cur_sym = symbols[sym_idx % len(symbols)]
        print(f"=== Cycle {i} | Sym:{cur_sym} | {desc} | Best:{bp} USD ===", flush=True)
        if not compile_box(): continue
        if not os.path.exists("Best_GoldHFT.ex5"): save_best(lvl, bp, 0, 0.0, 0.0, "Baseline")
        rp = r"C:\MT5\report.htm"
        if os.path.exists(rp): os.remove(rp)

        lines = [
            "[Common]",
            f"Login={login}",
            f"Password={pwd}",
            f"Server={srv}",
            "ProxyEnable=0",
            "[Tester]",
            "Expert=GoldHFT.ex5",
            f"Symbol={cur_sym}",
            "Period=M1",
            "Model=1",
            "Optimization=0",
            f"FromDate={f_dt}",
            f"ToDate={t_dt}",
            "Deposit=10",
            "Currency=USD",
            "Leverage=1000",
            f"Spread={sp}",
            f"ExecutionMode={lat}",
            "Report=report.htm",
            "ReplaceReport=1",
            "ShutdownTerminal=1"
        ]
        ini_path = r"C:\MT5\tester.ini"
        open(ini_path, "w", encoding="utf-16").write("\(\r\\)n".join(lines) + "\(\r\\)n")
        try:
            subprocess.run([MT5, "/portable", "/config:" + ini_path], timeout=120)
        except subprocess.TimeoutExpired:
            print("MT5 Timeout! Killing process...", flush=True)
            subprocess.run(["taskkill", "/F", "/IM", "terminal64.exe"], check=False)

        if not os.path.exists(rp):
            print(f"No report for {cur_sym}! Checking MT5 logs...", flush=True)
            for folder in [r"C:\MT5\logs", r"C:\MT5\Tester\logs"]:
                logs = sorted(glob.glob(os.path.join(folder, "*.log")))
                if logs: print(read_auto(logs[-1])[-800:], flush=True)
            sym_idx += 1
            time.sleep(5); continue

        rep = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", read_auto(rp)))
        mp = re.search(r"Total Net Profit\s*([-\d\.,]+)", rep); prof = float(mp.group(1).replace(",", "")) if mp else 0.0
        mt = re.search(r"Total Trades\s*(\d+)", rep); tr = int(mt.group(1)) if mt else 0
        mw = re.search(r"Profit Trades[^\(]*\(([\d\.]+)%", rep); wr = float(mw.group(1)) if mw else 0.0
        md = re.search(r"Drawdown[^\(]*\(([\d\.]+)%", rep); dd = float(md.group(1)) if md else 50.0
        sc = prof if (tr == 0 or prof <= 0) else (prof * (wr / 100.0) * (min(tr, 1000) / 50.0)) / max(dd, 3.0)
        print(f"REAL RESULT ({cur_sym}) -> Profit:{prof} USD | Trades:{tr} | WR:{wr}% | DD:{dd}% | Score:{round(sc,2)}", flush=True)
        open("history_log.txt", "a", encoding="utf-8").write(f"\n[C{i}|L{lvl}|P:{prof}|T:{tr}|W:{wr}%|DD:{dd}%|S:{round(sc,2)}] {rep[:1500]}\n")
        lessons, cd, bc = open("lessons_learned.txt", encoding="utf-8").read()[-1200:], open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read(), open("Best_GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        if tr == 0:
            plan, base = f"0 trades on {cur_sym}! Build 4 fast M1 entry engines compounding from 10 USD.", bc
        else:
            st = "NEW_RECORD" if (prof > bp and sc > bs) else "FAILED"
            an = groq("Elite Gold Quant Analyst. Push net profit infinitely higher from 10 USD deposit. End with LESSON: + 1 sentence.", f"Status:{st} | Env:{desc} | Profit:{prof} USD (Best:{bp}) | Trades:{tr} | WR:{wr}% | DD:{dd}%\nLessons:\n{lessons}\nReport:{rep[:1000]}", 0.75)
            if not an: continue
            if "LESSON:" in an: open("lessons_learned.txt", "a", encoding="utf-8").write(an.split("LESSON:")[-1].strip()[:200] + "\n")
            plan = an
            if prof > bp and tr >= 20:
                bp, wins = prof, wins + 1
                open("best_profit.txt", "w").write(str(bp)); open("best_score.txt", "w").write(str(max(bs, sc))); open("wins_in_lvl.txt", "w").write(str(wins))
                save_best(lvl, prof, tr, wr, dd, plan[:1000])
                print(f"NEW RECORD: {bp} USD! ({wins}/2)", flush=True); base = cd
                if wins >= 2 and lvl < 6:
                    lvl += 1; open("difficulty_level.txt", "w").write(str(lvl)); open("wins_in_lvl.txt", "w").write("0"); open("best_score.txt", "w").write("-999999.0")
                    print(f"ESCALATING -> Level {lvl}!", flush=True)
            else: base = bc
        time.sleep(20)
        nc = re.sub(r"```mql5|```cpp|```", "", groq("Master MQL5 Architect. 100% FREEDOM to invent multi-regime Gold strategies compounding from 10 USD. Keep code concise (<140 lines), valid MQL5 (#property strict) with IndicatorRelease(). Output ONLY raw code.", f"LESSONS:\n{lessons}\nPLAN:\n{plan[:900]}\nCODE:\n{base}", 0.9)).strip()
        if len(nc) > 250: open("GoldHFT.mq5", "w", encoding="utf-8").write(nc); print("Upgraded GoldHFT.mq5!", flush=True)
        if i % 3 == 0: push_git(f"Cycle {i} [Lvl {lvl} | Best: {bp} USD]")
        time.sleep(20)
    push_git(f"6h Session Complete [Lvl {lvl} | Best: {bp} USD]")

if __name__ == "__main__":
    main()
     
