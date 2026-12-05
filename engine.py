import os,subprocess,shutil,time,re,json,urllib.request,glob,base64

def setup_mt5():
    if not os.path.exists(r"C:\MT5\terminal64.exe"):
        exe=os.path.abspath("mt5setup.exe")
        os.makedirs(r"C:\MT5",exist_ok=True)
        for cmd in [[exe,"/auto",r"/path:C:\MT5"],[exe,"/auto"],[exe,"/S",r"/D=C:\MT5"]]:
            if not os.path.exists(r"C:\MT5\terminal64.exe"): subprocess.run(cmd,check=False)
        if not os.path.exists(r"C:\MT5\terminal64.exe"):
            fs=glob.glob(r"C:\**\terminal64.exe",recursive=True)
            if not fs: raise RuntimeError("MT5 install failed")
            shutil.copytree(os.path.dirname(fs[0]),r"C:\MT5",dirs_exist_ok=True)
    os.makedirs(r"C:\MT5\MQL5\Experts",exist_ok=True)
    if not os.path.exists("Best_GoldHFT.mq5"): shutil.copy("GoldHFT.mq5","Best_GoldHFT.mq5")
    for fn,v in [("difficulty_level.txt","1"),("best_profit.txt","20.0"),("best_score.txt","-999999.0"),("wins_in_lvl.txt","0"),("history_log.txt","=== INFINITE EVOLUTION LOG ===\n"),("BOT_DETAILS.txt","Init...\n"),("lessons_learned.txt","=== AUTOPSY LESSONS ===\n")]:
        if not os.path.exists(fn): open(fn,"w",encoding="utf-8").write(v)

def call_groq(sp,up,t):
    u=base64.b64decode("aHR0cHM6Ly9hcGkuZ3JvcS5jb20vb3BlbmFpL3YxL2NoYXQvY29tcGxldGlvbnM=").decode()
    d=json.dumps({"model":"llama-3.3-70b-versatile","temperature":t,"max_tokens":8000,"messages":[{"role":"system","content":sp},{"role":"user","content":up}]}).encode()
    req=urllib.request.Request(u,data=d,headers={"Authorization":"Bearer "+os.environ["GROQ_KEY"].strip(),"Content-Type":"application/json","User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=75) as r: return json.loads(r.read().decode())["choices"][0]["message"]["content"]

def instant_compile_sandbox():
    for attempt in range(3):
        shutil.copy("GoldHFT.mq5",r"C:\MT5\MQL5\Experts\GoldHFT.mq5")
        subprocess.run([r"C:\MT5\metaeditor64.exe",r"/compile:C:\MT5\MQL5\Experts\GoldHFT.mq5","/log"])
        rl=open(r"C:\MT5\MQL5\Experts\GoldHFT.log","rb").read() if os.path.exists(r"C:\MT5\MQL5\Experts\GoldHFT.log") else b""
        lt=rl.decode("utf-16",errors="ignore") if b"\x00" in rl else rl.decode("utf-8",errors="ignore")
        if "0 errors" in lt: return True
        print(f"Sandbox Fix {attempt+1}/3...",flush=True)
        code=open("GoldHFT.mq5",encoding="utf-8",errors="ignore").read()
        fixed=call_groq("Fix MQL5 compiler errors. Return ONLY raw valid MQL5 code without markdown.",f"Errors:\n{lt[-1500:]}\nCode:\n{code}",0.2)
        fixed=re.sub(r"```mql5|```cpp|```","",fixed).strip()
        if len(fixed)>250: open("GoldHFT.mq5","w",encoding="utf-8").write(fixed)
    return False

def save_pkg(lvl,p,tr,wr,dd,notes):
    shutil.copy("GoldHFT.mq5","Best_GoldHFT.mq5")
    if os.path.exists(r"C:\MT5\MQL5\Experts\GoldHFT.ex5"): shutil.copy(r"C:\MT5\MQL5\Experts\GoldHFT.ex5","Best_GoldHFT.ex5")
    open("BOT_DETAILS.txt","w",encoding="utf-8").write(f"Level:{lvl} | Deposit:10 USD | Record Profit:{p} USD | Trades:{tr} | WinRate:{wr}% | DD:{dd}%\nArchitecture & Evolution Notes:\n{notes}\n")

def push_git(m):
    fs=[f for f in ["GoldHFT.mq5","Best_GoldHFT.mq5","Best_GoldHFT.ex5","difficulty_level.txt","best_profit.txt","best_score.txt","wins_in_lvl.txt","history_log.txt","BOT_DETAILS.txt","lessons_learned.txt"] if os.path.exists(f)]
    subprocess.run(["git","add"]+fs); subprocess.run(["git","commit","-m",m]); subprocess.run(["git","push"])

def main():
    setup_mt5()
    subprocess.run(["git","config","--global","user.name","Infinite Quant Council"])
    subprocess.run(["git","config","--global","user.email","council@quant.local"])
    lvls={
        1:("2026.07.01","2026.08.01","20","10","Lvl1 July 2026 Real Ticks (20pt Spread)"),
        2:("2026.08.01","2026.09.01","25","25","Lvl2 Aug 2026 Real Ticks (25pt Spread)"),
        3:("2026.09.01","2026.10.01","30","40","Lvl3 Sep 2026 Real Ticks (30pt Spread)"),
        4:("2026.10.01","2026.11.01","35","60","Lvl4 Oct 2026 Real Ticks (35pt Spread)"),
        5:("2026.11.01","2026.12.01","40","80","Lvl5 Nov 2026 Real Ticks (40pt Spread)"),
        6:("2026.07.01","2026.12.01","45","100","Lvl6 Full 5-Month Gauntlet (45pt Spread)")
    }
    for i in range(1,36):
        lvl=min(6,int(open("difficulty_level.txt").read().strip()))
        f_dt,t_dt,sp,lat,desc=lvls[lvl]
        bp=float(open("best_profit.txt").read().strip())
        bs=float(open("best_score.txt").read().strip())
        wins=int(open("wins_in_lvl.txt").read().strip())
        dynamic_goal=round(bp*1.5,2)
        print(f"=== Cycle {i} | {desc} | Record:{bp} USD | NextGoal:{dynamic_goal} USD ===",flush=True)
        if not instant_compile_sandbox():
            shutil.copy("Best_GoldHFT.mq5","GoldHFT.mq5"); continue
        if not os.path.exists("Best_GoldHFT.ex5"): save_pkg(lvl,bp,0,0.0,0.0,"Baseline")
        if os.path.exists(r"C:\MT5\report.htm"): os.remove(r"C:\MT5\report.htm")
        ini=open("tester.ini",encoding="utf-8").read()
        for k,v in [("MT5_LOGIN_PLACEHOLDER",os.environ["MT5_LOGIN"].strip()),("MT5_PASSWORD_PLACEHOLDER",os.environ["MT5_PASSWORD"].strip()),("MT5_SERVER_PLACEHOLDER",os.environ["MT5_SERVER"].strip()),("FROM_DATE_PLACEHOLDER",f_dt),("TO_DATE_PLACEHOLDER",t_dt),("SPREAD_PLACEHOLDER",sp),("LATENCY_PLACEHOLDER",lat)]: ini=ini.replace(k,v)
        open(r"C:\MT5\tester.ini","w",encoding="ascii").write(ini)
        subprocess.run([r"C:\MT5\terminal64.exe","/portable",r"/config:C:\MT5\tester.ini"])
        rr=open(r"C:\MT5\report.htm","rb").read() if os.path.exists(r"C:\MT5\report.htm") else b""
        rep=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",rr.decode("utf-16",errors="ignore") if b"\x00" in rr else rr.decode("utf-8",errors="ignore")))
        mp=re.search(r"Total Net Profit\s*([-\d\.,]+)",rep); prof=float(mp.group(1).replace(",","")) if mp else -999999.0
        mt=re.search(r"Total Trades\s*(\d+)",rep); tr=int(mt.group(1)) if mt else 0
        mw=re.search(r"Profit Trades[^\(]*\(([\d\.]+)%",rep); wr=float(mw.group(1)) if mw else 0.0
        md=re.search(r"Drawdown[^\(]*\(([\d\.]+)%",rep); dd=float(md.group(1)) if md else 50.0
        score=prof if (tr==0 or prof<=0) else (prof*(wr/100.0)*(min(tr,1000)/50.0))/max(dd,3.0)
        print(f"Profit:{prof} USD | Trades:{tr} | WR:{wr}% | DD:{dd}% | Score:{round(score,2)}",flush=True)
        open("history_log.txt","a",encoding="utf-8").write(f"\n[C{i}|L{lvl}|P:{prof} USD|T:{tr}|W:{wr}%|DD:{dd}%|S:{round(score,2)}] {rep[:2000]}\n")
        lessons=open("lessons_learned.txt",encoding="utf-8").read()[-1800:]
        code=open("GoldHFT.mq5",encoding="utf-8",errors="ignore").read()
        bc=open("Best_GoldHFT.mq5",encoding="utf-8",errors="ignore").read()
        if tr==0 or not rep.strip():
            plan="CRITICAL: 0 trades! Scrap filters and build 4 ultra-fast XAUUSD M1 entry engines (Tick Velocity, Breakout, Liquidity Sweep, News Spike) compounding aggressively from 10 USD."
            base=bc
        else:
            status="NEW_RECORD" if (prof>bp and score>bs) else "FAILED_TO_BEAT_RECORD"
            analysis=call_groq("Elite Gold Quant Autopsy & Evolution Analyst. Mission: push net profit infinitely higher from a 10 USD deposit across all market regimes by merging strategies and aggressive safe compounding. End reply with 'LESSON:' + 1 concise sentence.",f"Status:{status} | Env:{desc} | Profit:{prof} USD (Record:{bp} USD, Goal:{dynamic_goal} USD) | Trades:{tr} | WR:{wr}% | DD:{dd}%\nPast Lessons:\n{lessons}\nReport:{rep[:1500]}\nIf FAILED, dissect exact failure cause and design stronger filters + new entry systems. If NEW_RECORD, scale compounding and merge new alpha.",0.75)
            if "LESSON:" in analysis: open("lessons_learned.txt","a",encoding="utf-8").write(analysis.split("LESSON:")[-1].strip()[:220]+"\n")
            plan=analysis
            if prof>bp and tr>=30:
                bp=prof; wins+=1
                open("best_profit.txt","w").write(str(bp))
                open("best_score.txt","w").write(str(max(bs,score)))
                open("wins_in_lvl.txt","w").write(str(wins))
                save_pkg(lvl,prof,tr,wr,dd,plan[:1000])
                print(f"NEW ALL-TIME RECORD: {bp} USD! (Wins in Lvl {lvl}: {wins}/2)",flush=True)
                base=code
                if wins>=2 and lvl<6:
                    lvl+=1; open("difficulty_level.txt","w").write(str(lvl)); open("wins_in_lvl.txt","w").write("0"); open("best_score.txt","w").write("-999999.0")
                    print(f"ESCALATING DIFFICULTY -> Level {lvl}!",flush=True)
            else:
                print(f"Below record ({prof} vs {bp}). Reverting to Best & mutating new strategy merge...",flush=True)
                base=bc
        nc=call_groq("Master MQL5 Architect with 100% UNBOUNDED CREATIVITY. Invent, merge, and mutate multi-regime strategies (Trend, Chop, News Spikes, Order Flow) to shatter the profit record from a 10 USD deposit. Output ONLY raw valid MQL5 code (#property strict) with IndicatorRelease(). NO markdown.",f"LESSONS:\n{lessons}\nAUTOPSY & UPGRADE PLAN:\n{plan}\nBASE CODE:\n{base}",0.92)
        nc=re.sub(r"```mql5|```cpp|```","",nc).strip()
        if len(nc)>250: open("GoldHFT.mq5","w",encoding="utf-8").write(nc); print("Deployed evolved GoldHFT.mq5!",flush=True)
        if i%4==0: push_git(f"Cycle {i} [Lvl {lvl} | Record: {bp} USD]")
        time.sleep(3)
    push_git(f"Session Complete [Lvl {lvl} | Record: {bp} USD]")

if __name__=="__main__": main()
      
