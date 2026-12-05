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
    for fn,v in [("difficulty_level.txt","1"),("best_profit.txt","15.0"),("history_log.txt","=== LOG ===\n"),("BOT_DETAILS.txt","Init...\n")]:
        if not os.path.exists(fn): open(fn,"w",encoding="utf-8").write(v)

def call_groq(sp,up,t):
    u=base64.b64decode("aHR0cHM6Ly9hcGkuZ3JvcS5jb20vb3BlbmFpL3YxL2NoYXQvY29tcGxldGlvbnM=").decode()
    d=json.dumps({"model":"llama-3.3-70b-versatile","temperature":t,"max_tokens":8000,"messages":[{"role":"system","content":sp},{"role":"user","content":up}]}).encode()
    req=urllib.request.Request(u,data=d,headers={"Authorization":"Bearer "+os.environ["GROQ_KEY"].strip(),"Content-Type":"application/json","User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=75) as r: return json.loads(r.read().decode())["choices"][0]["message"]["content"]

def save_pkg(lvl,p,tr,wr,notes):
    shutil.copy("GoldHFT.mq5","Best_GoldHFT.mq5")
    if os.path.exists(r"C:\MT5\MQL5\Experts\GoldHFT.ex5"): shutil.copy(r"C:\MT5\MQL5\Experts\GoldHFT.ex5","Best_GoldHFT.ex5")
    open("BOT_DETAILS.txt","w",encoding="utf-8").write(f"Level:{lvl} | Deposit:10 USD | Profit:{p} USD | Trades:{tr} | WinRate:{wr}\nNotes:\n{notes}\n")

def push_git(m):
    fs=[f for f in ["GoldHFT.mq5","Best_GoldHFT.mq5","Best_GoldHFT.ex5","difficulty_level.txt","best_profit.txt","history_log.txt","BOT_DETAILS.txt"] if os.path.exists(f)]
    subprocess.run(["git","add"]+fs); subprocess.run(["git","commit","-m",m]); subprocess.run(["git","push"])

def main():
    setup_mt5()
    subprocess.run(["git","config","--global","user.name","Quant Council"])
    subprocess.run(["git","config","--global","user.email","ai@quant.local"])
    lvls={1:("2026.07.01","2026.08.01","20","10",180.0,"Lvl1 July 20pt"),2:("2026.08.01","2026.09.01","25","25",250.0,"Lvl2 Aug 25pt"),3:("2026.09.01","2026.10.01","30","40",350.0,"Lvl3 Sep 30pt"),4:("2026.10.01","2026.11.01","35","60",500.0,"Lvl4 Oct 35pt"),5:("2026.11.01","2026.12.01","40","80",750.0,"Lvl5 Nov 40pt"),6:("2026.07.01","2026.12.01","45","100",1500.0,"Lvl6 5Mo 45pt")}
    for i in range(1,36):
        lvl=min(6,int(open("difficulty_level.txt").read().strip()))
        f_dt,t_dt,sp,lat,goal,desc=lvls[lvl]
        bp=float(open("best_profit.txt").read().strip())
        print(f"=== Cycle {i} | {desc} ===",flush=True)
        shutil.copy("GoldHFT.mq5",r"C:\MT5\MQL5\Experts\GoldHFT.mq5")
        subprocess.run([r"C:\MT5\metaeditor64.exe",r"/compile:C:\MT5\MQL5\Experts\GoldHFT.mq5","/log"])
        rl=open(r"C:\MT5\MQL5\Experts\GoldHFT.log","rb").read() if os.path.exists(r"C:\MT5\MQL5\Experts\GoldHFT.log") else b""
        lt=rl.decode("utf-16",errors="ignore") if b"\x00" in rl else rl.decode("utf-8",errors="ignore")
        code=open("GoldHFT.mq5",encoding="utf-8",errors="ignore").read()
        bc=open("Best_GoldHFT.mq5",encoding="utf-8",errors="ignore").read()
        if "0 errors" in lt:
            if not os.path.exists("Best_GoldHFT.ex5"): save_pkg(lvl,bp,"0","0%","Init")
            if os.path.exists(r"C:\MT5\report.htm"): os.remove(r"C:\MT5\report.htm")
            ini=open("tester.ini",encoding="utf-8").read()
            for k,v in [("MT5_LOGIN_PLACEHOLDER",os.environ["MT5_LOGIN"].strip()),("MT5_PASSWORD_PLACEHOLDER",os.environ["MT5_PASSWORD"].strip()),("MT5_SERVER_PLACEHOLDER",os.environ["MT5_SERVER"].strip()),("FROM_DATE_PLACEHOLDER",f_dt),("TO_DATE_PLACEHOLDER",t_dt),("SPREAD_PLACEHOLDER",sp),("LATENCY_PLACEHOLDER",lat)]: ini=ini.replace(k,v)
            open(r"C:\MT5\tester.ini","w",encoding="ascii").write(ini)
            subprocess.run([r"C:\MT5\terminal64.exe","/portable",r"/config:C:\MT5\tester.ini"])
            rr=open(r"C:\MT5\report.htm","rb").read() if os.path.exists(r"C:\MT5\report.htm") else b""
            rep=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",rr.decode("utf-16",errors="ignore") if b"\x00" in rr else rr.decode("utf-8",errors="ignore")))
            mp=re.search(r"Total Net Profit\s*([-\d\.,]+)",rep); prof=float(mp.group(1).replace(",","")) if mp else -999999.0
            mt=re.search(r"Total Trades\s*(\d+)",rep); tr=mt.group(1) if mt else "0"
            mw=re.search(r"Profit Trades[^\(]*\(([\d\.]+%)",rep); wr=mw.group(1) if mw else "0%"
            print(f"Profit:{prof} USD | Trades:{tr} | WR:{wr}",flush=True)
            open("history_log.txt","a",encoding="utf-8").write(f"\n[C{i}|L{lvl}|P:{prof}|T:{tr}|W:{wr}] {rep[:2500]}\n")
            if int(tr)==0 or not rep.strip():
                plan="0 trades! Build 4 fast XAUUSD M1 entry engines (Tick Velocity, Breakout, Liquidity Sweep, News Spike) compounding from 10 USD."
                base=bc
            else:
                plan=call_groq("Chief Gold Quant Analyst. Goal: turn 10 into 180+ USD in hours via 300-500 scalping trades/day, 80%+ win rate.",f"Env:{desc} Profit:{prof} USD Trades:{tr} WR:{wr} Rep:{rep[:1800]}. Design radical multi-strategy upgrade.",0.75)
                if prof>=goal and lvl<6:
                    open("difficulty_level.txt","w").write(str(lvl+1)); open("best_profit.txt","w").write("15.0"); save_pkg(lvl,prof,tr,wr,plan[:1000]); base=code
                elif prof>bp:
                    open("best_profit.txt","w").write(str(prof)); save_pkg(lvl,prof,tr,wr,plan[:1000]); base=code
                else: base=bc
            nc=call_groq("Master MQL5 Architect. 100% FREEDOM to combine multi-regime strategies (Trend, Range, News Spikes) compounding safely from 10 to 180+ USD. Output ONLY raw valid MQL5 code (#property strict) with IndicatorRelease(). NO markdown.",f"PLAN:\n{plan}\nCODE:\n{base}",0.9)
        else:
            print("Compile Error -> Fixing...",flush=True)
            nc=call_groq("Fix MQL5 errors. Return ONLY raw valid MQL5 code without markdown.",f"Errors:\n{lt[-1500:]}\nCode:\n{code}",0.2)
        nc=re.sub(r"```mql5|```cpp|```","",nc).strip()
        if len(nc)>250: open("GoldHFT.mq5","w",encoding="utf-8").write(nc); print("Upgraded GoldHFT.mq5!",flush=True)
        if i%4==0: push_git(f"Cycle {i} [L{lvl}|Best:{bp} USD]")
        time.sleep(4)
    push_git(f"Session Done [L{lvl}|Best:{bp} USD]")

if __name__=="__main__": main()
            
