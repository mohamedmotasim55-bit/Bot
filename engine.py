import os
import re
import time
import shutil
import subprocess
from mt5_utils import compile_ea, run_backtest
from ai_brain import analyze_and_plan, generate_code

# --- الإعدادات ---
CURRENT_EA = 'GoldHFT.mq5'
BEST_EA = 'Best_GoldHFT.mq5'
REPORT_PATH = r'C:\MT5\report.htm'
INI_FILE = r'C:\MT5\tester.ini'
TARGET_PROFIT = 50000.0 

def read_txt(filename, default=""):
    if not os.path.exists(filename): return default
    return open(filename, 'r', encoding='utf-8').read().strip()

def write_txt(filename, content):
    open(filename, 'w', encoding='utf-8').write(str(content))

def push_git(commit_msg):
    files = [CURRENT_EA, BEST_EA, 'best_profit.txt', 'best_score.txt', 'history_log.txt', 'lessons_learned.txt', 'FINAL_RESULTS_REPORT.txt']
    existing_files = [f for f in files if os.path.exists(f)]
    subprocess.run(['git', 'add'] + existing_files)
    subprocess.run(['git', 'commit', '-m', commit_msg])
    subprocess.run(['git', 'push'])

def main_loop():
    print("[START] Starting Ultra-Aggressive Infinite Quant Institution Engine...")
    
    best_profit = float(read_txt('best_profit.txt', '0.0'))
    cycle = 0
    
    if not os.path.exists('tester.ini'):
        print("[ERROR] tester.ini not found.")
        return

    while True:
        cycle += 1
        
        if best_profit >= TARGET_PROFIT:
            print(f"[GOAL REACHED] ${best_profit} USD. Stopping the loop.")
            push_git(f"FINAL GOAL REACHED: {best_profit} USD")
            break 
            
        print(f"\n=== Cycle {cycle} | Best Profit: {best_profit} USD | Target: {TARGET_PROFIT} USD ===")
        
        # 1. الترجمة
        compiled, compile_log = compile_ea(CURRENT_EA)
        if not compiled:
            print(f"[WARN] Compilation Failed. Reason: {compile_log[:200]}")
            
            # قراءة الكود الحالي
            code = read_txt(CURRENT_EA)
            if not code or len(code) < 200:
                print("[ERROR] Current code is empty or corrupted. Reverting to Best_GoldHFT.mq5")
                shutil.copy(BEST_EA, CURRENT_EA)
                continue
                
            print("[INFO] Asking AI to fix the code...")
            fix_prompt = f"Errors:\n{compile_log[-1500:]}\n\nCode:\n{code[:4000]}"
            fixed_code = generate_code("Fix compilation errors. Return ONLY raw code.", "", fix_prompt)
            
            if fixed_code and len(fixed_code) > 200:
                fixed_code = re.sub(r'```mql5|```', '', fixed_code).strip()
                write_txt(CURRENT_EA, fixed_code)
                print("[SUCCESS] AI provided a fix. Trying again...")
            else:
                print("[ERROR] AI failed to provide a fix (API limit or error). Reverting to Best_GoldHFT.mq5")
                shutil.copy(BEST_EA, CURRENT_EA)
                
            time.sleep(15) # انتظار أطول لتجنب ضرب الـ Rate Limit
            continue
            
        # 2. تشغيل الباك تست
        print("[INFO] Running Backtest on MT5...")
        report_data = run_backtest(INI_FILE, REPORT_PATH)
        
        if not report_data:
            print("[ERROR] Backtest failed. Is MT5 running?")
            time.sleep(10)
            continue
            
        print(f"[DATA] Profit: {report_data['profit']} USD | Trades: {report_data['trades']} | WR: {report_data['win_rate']}% | DD: {report_data['drawdown']}%")
        
        # 3. تسجيل النتائج
        log_entry = f"\n[C{cycle}|P:{report_data['profit']}|T:{report_data['trades']}|W:{report_data['win_rate']}%|DD:{report_data['drawdown']}%]"
        with open('history_log.txt', 'a', encoding='utf-8') as f:
            f.write(log_entry)
            
        # 4. تحليل النتائج
        lessons = read_txt('lessons_learned.txt', '')
        plan = analyze_and_plan(report_data, best_profit, lessons)
        
        if not plan:
            print("[WARN] AI Analysis failed. Using previous best.")
            base_code = read_txt(BEST_EA)
        else:
            if 'LESSON:' in plan:
                lesson_text = plan.split('LESSON:')[-1].strip()[:200]
                with open('lessons_learned.txt', 'a', encoding='utf-8') as f:
                    f.write(lesson_text + '\n')
                    
            # 5. تحديث البوت الأفضل
            current_profit = report_data['profit']
            if current_profit > best_profit and report_data['trades'] >= 50:
                best_profit = current_profit
                write_txt('best_profit.txt', best_profit)
                shutil.copy(CURRENT_EA, BEST_EA)
                write_txt('FINAL_RESULTS_REPORT.txt', report_data['raw_text'])
                print(f"[NEW RECORD] {best_profit} USD.")
                push_git(f"Cycle {cycle}: New Record {best_profit} USD")
                base_code = read_txt(CURRENT_EA)
            else:
                print("[INFO] Failed to beat record. Keeping best bot.")
                base_code = read_txt(BEST_EA)
                
        # 6. توليد كود جديد
        print("[AI] Generating new aggressive code...")
        new_code = generate_code(plan, lessons, base_code)
        
        if new_code:
            new_code = re.sub(r'```mql5|```', '', new_code).strip()
            if len(new_code) > 250:
                write_txt(CURRENT_EA, new_code)
                print("[SUCCESS] Code updated.")
            else:
                print("[WARN] Code too short. Reverting to Best.")
                shutil.copy(BEST_EA, CURRENT_EA)
        else:
            print("[WARN] AI failed to generate code. Reverting to Best.")
            shutil.copy(BEST_EA, CURRENT_EA)
            
        time.sleep(10)

if __name__ == "__main__":
    main_loop()
