import os, subprocess, shutil, re, glob
from ai_brain import groq

MT5 = r"C:\MT5\terminal64.exe"
META = r"C:\MT5\metaeditor64.exe"
EXP = r"C:\MT5\MQL5\Experts"
LF = chr(10)
CRLF = chr(13) + chr(10)

BASE_MQ5 = LF.join([
    "#property strict",
    "#include <Trade\\Trade.mqh>",
    "CTrade tr;",
    "int OnInit(){",
    " tr.SetTypeFillingBySymbol(_Symbol);",
    " return(INIT_SUCCEEDED);",
    "}",
    "void OnTick(){",
    " double a=SymbolInfoDouble(_Symbol,SYMBOL_ASK);",
    " double b=SymbolInfoDouble(_Symbol,SYMBOL_BID);",
    " for(int i=PositionsTotal()-1;i>=0;i--){",
    "  ulong tk=PositionGetTicket(i);",
    "  if(PositionSelectByTicket(tk)){",
    "   double op=PositionGetDouble(POSITION_PRICE_OPEN);",
    "   double sl=PositionGetDouble(POSITION_SL);",
    "   double tp=PositionGetDouble(POSITION_TP);",
    "   long ty=PositionGetInteger(POSITION_TYPE);",
    "   if(ty==0 && b-op>30*_Point && sl<op)",
    "    tr.PositionModify(tk,op+8*_Point,tp);",
    "   if(ty==1 && op-a>30*_Point && (sl>op||sl==0))",
    "    tr.PositionModify(tk,op-8*_Point,tp);",
    "  }",
    " }",
    " long sp=SymbolInfoInteger(_Symbol,SYMBOL_SPREAD);",
    " if(PositionsTotal()<4 && sp<=35){",
    "  int h1=iMA(_Symbol,PERIOD_M1,3,0,MODE_EMA,1);",
    "  int h2=iMA(_Symbol,PERIOD_M1,9,0,MODE_EMA,1);",
    "  int hr=iRSI(_Symbol,PERIOD_M1,5,1);",
    "  double f[],s[],r[];",
    "  ArraySetAsSeries(f,true);ArraySetAsSeries(s,true);",
    "  ArraySetAsSeries(r,true);",
    "  CopyBuffer(h1,0,0,2,f);CopyBuffer(h2,0,0,2,s);",
    "  CopyBuffer(hr,0,0,1,r);",
    "  IndicatorRelease(h1);IndicatorRelease(h2);",
    "  IndicatorRelease(hr);",
    "  double bal=AccountInfoDouble(ACCOUNT_BALANCE);",
    "  double lot=NormalizeDouble(bal/5000.0,2);",
    "  if(lot<0.01)lot=0.01; if(lot>5.0)lot=5.0;",
    "  if((f[0]>s[0]&&f[1]<=s[1])||r[0]<20)",
    "   tr.Buy(lot,_Symbol,a,a-60*_Point,a+120*_Point);",
    "  if((f[0]<s[0]&&f[1]>=s[1])||r[0]>80)",
    "   tr.Sell(lot,_Symbol,b,b+60*_Point,b-120*_Point);",
    " }",
    "}"
])

def setup():
    if not os.path.exists(MT5):
        exe = os.path.abspath("mt5setup.exe")
        os.makedirs(r"C:\MT5", exist_ok=True)
        cmds = [
            [exe, "/auto", r"/path:C:\MT5"],
            [exe, "/auto"],
            [exe, "/S", r"/D=C:\MT5"]
        ]
        for c in cmds:
            if not os.path.exists(MT5):
                subprocess.run(c, check=False)
        if not os.path.exists(MT5):
            fs = glob.glob(r"C:\**\terminal64.exe", recursive=True)
            shutil.copytree(os.path.dirname(fs[0]), r"C:\MT5", dirs_exist_ok=True)
    os.makedirs(EXP, exist_ok=True)
    if not os.path.exists("Best_GoldHFT.mq5"):
        open("Best_GoldHFT.mq5", "w").write(BASE_MQ5)
    init_files = [
        ("difficulty_level.txt", "1"),
        ("best_profit.txt", "5.0"),
        ("best_score.txt", "-999999.0"),
        ("wins_in_lvl.txt", "0"),
        ("history_log.txt", "=== LOG ===" + LF),
        ("BOT_DETAILS.txt", "Init" + LF),
        ("lessons_learned.txt", "=== LESSONS ===" + LF)
    ]
    for fn, v in init_files:
        if not os.path.exists(fn):
            open(fn, "w", encoding="utf-8").write(v)

def read_auto(p):
    if not os.path.exists(p):
        return ""
    raw = open(p, "rb").read()
    enc = "utf-16" if b"\x00" in raw else "utf-8"
    return raw.decode(enc, errors="ignore")

def compile_box():
    mq = os.path.join(EXP, "GoldHFT.mq5")
    lg = os.path.join(EXP, "GoldHFT.log")
    for _ in range(2):
        shutil.copy("GoldHFT.mq5", mq)
        subprocess.run([META, "/compile:" + mq, "/log"])
        lt = read_auto(lg)
        if "0 errors" in lt:
            return True
        cd = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        msg = "Errors:" + LF + lt[-1000:] + LF + "Code:" + LF + cd
        fx = groq("Fix MQL5 errors. Return ONLY raw code.", msg, 0.2)
        fx = re.sub(r"```mql5|```cpp|```", "", fx).strip()
        if len(fx) > 250:
            open("GoldHFT.mq5", "w", encoding="utf-8").write(fx)
    shutil.copy("Best_GoldHFT.mq5", "GoldHFT.mq5")
    shutil.copy("GoldHFT.mq5", mq)
    subprocess.run([META, "/compile:" + mq, "/log"])
    return "0 errors" in read_auto(lg)

def run_test(login, pwd, srv, f_dt, t_dt, sp, lat):
    rp = r"C:\MT5\report.htm"
    if os.path.exists(rp):
        os.remove(rp)
    lines = [
        "[Common]", f"Login={login}", f"Password={pwd}",
        f"Server={srv}", "ProxyEnable=0", "[Tester]",
        "Expert=GoldHFT.ex5", "Symbol=XAUUSD", "Period=M1",
        "Model=1", "Optimization=0", f"FromDate={f_dt}",
        f"ToDate={t_dt}", "Deposit=1000", "Currency=USD",
        "Leverage=3000", f"Spread={sp}",
        f"ExecutionMode={lat}", "Report=report.htm",
        "ReplaceReport=1", "ShutdownTerminal=1"
    ]
    ini_p = r"C:\MT5\tester.ini"
    open(ini_p, "w", encoding="utf-16").write(CRLF.join(lines) + CRLF)
    try:
        subprocess.run([MT5, "/portable", "/config:" + ini_p], timeout=120)
    except subprocess.TimeoutExpired:
        subprocess.run(["taskkill", "/F", "/IM", "terminal64.exe"], check=False)
    rep = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", read_auto(rp)))
    mp = re.search(r"Total Net Profit[^-\d]*([-\d\.,]+)", rep)
    mt = re.search(r"Total Trades[^\d]*(\d+)", rep)
    mw = re.search(r"Profit Trades[^\(]*\(([\d\.]+)%", rep)
    md = re.search(r"Drawdown[^\(]*\(([\d\.]+)%", rep)
    raw_p = float(mp.group(1).replace(",", "")) if mp else 0.0
    prof = round(raw_p / 100.0, 2)
    tr = int(mt.group(1)) if mt else 0
    wr = float(mw.group(1)) if mw else 0.0
    dd = float(md.group(1)) if md else 50.0
    return rep, prof, tr, wr, dd

def save_best(lvl, prof, tr, wr, dd, notes):
    shutil.copy("GoldHFT.mq5", "Best_GoldHFT.mq5")
    ex5 = os.path.join(EXP, "GoldHFT.ex5")
    if os.path.exists(ex5):
        shutil.copy(ex5, "Best_GoldHFT.ex5")
    hdr = f"Lvl:{lvl} | Start:10$ | Lev:1:3000 | Profit:{prof}$ | Tr:{tr} | WR:{wr}% | DD:{dd}%"
    open("BOT_DETAILS.txt", "w", encoding="utf-8").write(hdr + LF + notes + LF)

def push_git(m):
    names = [
        "GoldHFT.mq5", "Best_GoldHFT.mq5", "Best_GoldHFT.ex5",
        "difficulty_level.txt", "best_profit.txt", "best_score.txt",
        "wins_in_lvl.txt", "history_log.txt", "BOT_DETAILS.txt",
        "lessons_learned.txt"
    ]
    fs = [f for f in names if os.path.exists(f)]
    subprocess.run(["git", "add"] + fs)
    subprocess.run(["git", "commit", "-m", m])
    subprocess.run(["git", "push"])
