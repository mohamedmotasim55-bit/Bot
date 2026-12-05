import os, shutil, time, re, subprocess
from ai_brain import groq
from mt5_utils import setup, compile_box, run_test, save_best, push_git

LF = chr(10)

def main():
    setup()
    shutil.copy("Best_GoldHFT.mq5", "GoldHFT.mq5")
    login = os.environ.get("MT5_LOGIN", "").strip()
    pwd = os.environ.get("MT5_PASSWORD", "").strip()
    srv = os.environ.get("MT5_SERVER", "").strip()
    subprocess.run(["git", "config", "--global", "user.name", "Apex Council"])
    subprocess.run(["git", "config", "--global", "user.email", "ai@quant.local"])
    lvls = {
        1: ("2026.11.15", "2026.12.01", "20", "10", "Lvl1 Nov-W3 20pt"),
        2: ("2026.11.01", "2026.12.01", "25", "25", "Lvl2 Nov 25pt"),
        3: ("2026.10.15", "2026.12.01", "30", "40", "Lvl3 Oct-Nov 30pt"),
        4: ("2026.10.01", "2026.12.01", "35", "60", "Lvl4 2Mo 35pt"),
        5: ("2026.09.01", "2026.12.01", "40", "80", "Lvl5 3Mo 40pt"),
        6: ("2026.08.01", "2026.12.01", "45", "100", "Lvl6 4Mo 45pt")
    }
    t0, i = time.time(), 0
    while (time.time() - t0) < 19800:
        i += 1
        lvl = min(6, int(open("difficulty_level.txt").read().strip()))
        f_dt, t_dt, sp, lat, desc = lvls[lvl]
        bp = float(open("best_profit.txt").read().strip())
        bs = float(open("best_score.txt").read().strip())
        wins = int(open("wins_in_lvl.txt").read().strip())
        print(f"=== Cycle {i} | {desc} | Best:{bp} USD ===", flush=True)
        if not compile_box():
            continue
        if not os.path.exists("Best_GoldHFT.ex5"):
            save_best(lvl, bp, 0, 0.0, 0.0, "Baseline")
        rep, prof, tr, wr, dd = run_test(login, pwd, srv, f_dt, t_dt, sp, lat)
        sc = prof if (tr == 0 or prof <= 0) else (prof * (wr / 100.0) * (min(tr, 1500) / 40.0)) / max(dd, 2.0)
        print(f"REAL RESULT -> Profit:{prof} USD | Trades:{tr} | WR:{wr}% | DD:{dd}% | Score:{round(sc, 2)}", flush=True)
        log_line = f"{LF}[C{i}|L{lvl}|P:{prof}|T:{tr}|W:{wr}%|DD:{dd}%|S:{round(sc,2)}] {rep[:1500]}{LF}"
        open("history_log.txt", "a", encoding="utf-8").write(log_line)
        lessons = open("lessons_learned.txt", encoding="utf-8").read()[-1200:]
        cd = open("GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        bc = open("Best_GoldHFT.mq5", encoding="utf-8", errors="ignore").read()
        if tr == 0:
            plan = "0 trades! Build 5 simultaneous XAUUSD M1 entry engines compounding 1000 USC (10\$) to 150+\$ in hours at 1:3000."
            base = bc
        else:
            st = "NEW_RECORD" if (prof > bp and sc > bs) else "FAILED"
            sys_a = (
                "Chief Gold Forensic Analyst. Mission: turn 1000 USC (10, 1:3000 lev) into 150+ in hours "
                "across ALL market regimes via 5 combined entry engines and fast compounding. "
                "Dissect flaws and design a strictly stronger evolution. End with LESSON: + 1 sentence."
            )
            usr_a = (
                f"Status:{st} | Env:{desc} | Profit:{prof} (Best:bp) | Trades:{tr} | WR:{wr}% | DD:{dd}%" + LF +
                "Lessons:" + LF + lessons + LF + "Report:" + rep[:1000]
            )
            an = groq(sys_a, usr_a, 0.75)
            if not an:
                continue
            if "LESSON:" in an:
                open("lessons_learned.txt", "a", encoding="utf-8").write(an.split("LESSON:")[-1].strip()[:200] + LF)
            plan = an
            if prof > bp and tr >= 30:
                bp, wins = prof, wins + 1
                open("best_profit.txt", "w").write(str(bp))
                open("best_score.txt", "w").write(str(max(bs, sc)))
                open("wins_in_lvl.txt", "w").write(str(wins))
                save_best(lvl, prof, tr, wr, dd, plan[:1000])
                print(f"NEW RECORD: {bp} USD! ({wins}/2)", flush=True)
                base = cd
                if wins >= 2 and lvl < 6:
                    lvl += 1
                    open("difficulty_level.txt", "w").write(str(lvl))
                    open("wins_in_lvl.txt", "w").write("0")
                    open("best_score.txt", "w").write("-999999.0")
                    print(f"ESCALATING -> Level {lvl}!", flush=True)
            else:
                base = bc
        sys_m = (
            "Master MQL5 Architect with 100% UNBOUNDED CREATIVITY. Build an institutional XAUUSD M1 EA with "
            "5 independent entry systems (Trend, Range, Breakout, Liquidity Sweep, News Spike) + aggressive safe "
            "compounding (1000 USC / 10 -> 150+ in hours at 1:3000 lev) + instant trailing. "
            "Use tr.SetTypeFillingBySymbol(_Symbol) in OnInit() and IndicatorRelease(). "
            "Keep code clean (<150 lines). Output ONLY raw MQL5 code."
        )
        usr_m = "LESSONS:" + LF + lessons + LF + "PLAN:" + LF + plan[:900] + LF + "CODE:" + LF + base
        nc = re.sub(r"```mql5|```cpp|```", "", groq(sys_m, usr_m, 0.92)).strip()
        if len(nc) > 250:
            open("GoldHFT.mq5", "w", encoding="utf-8").write(nc)
            print("Upgraded GoldHFT.mq5!", flush=True)
        if i % 3 == 0:
            push_git(f"Cycle {i} [Lvl {lvl} | Best: {bp} USD]")
    push_git(f"6h Session Complete [Lvl {lvl} | Best: {bp} USD]")

if __name__ == "__main__":
    main()
    
