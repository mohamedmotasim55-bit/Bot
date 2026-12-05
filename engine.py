import os
import re
import time
import shutil
import subprocess
import datetime
import random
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

def get_random_week():
    """يولد تاريخ بداية ونهاية عشوائي (أسبوع كامل) من سنة 2025"""
    start_range = datetime.date(2025, 1, 1)
    end_range = datetime.date(2025, 12, 20) # نترك مساحة لأسبوع كامل قبل نهاية السنة
    
    delta_days = (end_range - start_range).days
    random_days = random.randint(0, delta_days)
    
    from_date = start_range + datetime.timedelta(days=random_days)
    to_date = from_date + datetime.timedelta(days=7)
    
    return from_date.strftime('%Y.%m.%d'), to_date.strftime('%Y.%m.%d')

def main_loop():
    print("[START] Starting Ultra-Aggressive Infinite Quant Institution Engine...")
    
    best_profit = float(read_txt('best_profit.txt', '0.0'))
    cycle = 0

    if not os.path.exists(INI_FILE):
        print("[ERROR] tester.ini not found.")
        return

    while True:
        cycle += 1
        
        # شرط التوقف: الوصول لـ 50 ألف دولار
        if best_profit >= TARGET_PROFIT:
            print(f"[GOAL REACHED] ${best_profit} USD. Stopping the loop.")
            push_git(f"FINAL GOAL REACHED: {best_profit} USD")
            break 
            
        # 1. توليد تاريخ عشوائي (أسبوع جديد كل مرة)
        f_date, t_date = get_random_week()
        print(f"\n=== Cycle {cycle} | Best Profit: {best_profit} USD ===")
        print(f"[INFO] Testing on NEW random week: {f_date} to {t_date}")
        
        # تحديث ملف tester.ini بالتاريخ الجديد
        ini_content = read_txt(INI_FILE)
        ini_content = re.sub(r'FromDate=.*', f'FromDate={f_date}', ini_content)
        ini_content = re.sub(r'ToDate=.*', f'ToDate={t_date}', ini_content)
        write_txt(INI_FILE, ini_content)

        # 2. الترجمة
        compiled, compile_log = compile_ea(CURRENT_EA)
        if not compiled:
            print(f"[WARN] Compilation Failed. Reverting to BEST code to avoid infinite loop.")
            shutil.copy(BEST_EA, CURRENT_EA)
            time.sleep(5)
            continue
            
        # 3. تشغيل الباك تست
        print("[INFO] Running Backtest on MT5...")
        report_data = run_backtest(INI_FILE, REPORT_PATH)
        
        if not report_data or report_data['trades'] == 0:
            print("[ERROR] Backtest failed or 0 trades. Reverting to BEST.")
            shutil.copy(BEST_EA, CURRENT_EA)
            time.sleep(10)
            continue
            
        print(f"[DATA] Profit: {report_data['profit']} USD | Trades: {report_data['trades']} | WR: {report_data['win_rate']}% | DD: {report_data['drawdown']}%")
        
        # 4. تسجيل النتائج
        log_entry = f"\n[C{cycle}|{f_date} to {t_date}|P:{report_data['profit']}|T:{report_data['trades']}|W:{report_data['win_rate']}%|DD:{report_data['drawdown']}%]"
        with open('history_log.txt', 'a', encoding='utf-8') as f:
            f.write(log_entry)
            
        # 5. التحليل بواسطة AI
        lessons = read_txt('lessons_learned.txt', '')
        plan = analyze_and_plan(report_data, best_profit, lessons)
        
        if not plan:
            print("[WARN] AI Analysis failed (API limit). Retrying...")
            time.sleep(30)
            continue
            
        if 'LESSON:' in plan:
            lesson_text = plan.split('LESSON:')[-1].strip()[:200]
            with open('lessons_learned.txt', 'a', encoding='utf-8') as f:
                f.write(lesson_text + '\n')
                
        # 6. شرط المضاعفة الصارم
        current_profit = report_data['profit']
        target_to_beat = best_profit * 2 if best_profit > 0 else 1.0 
        
        if current_profit >= target_to_beat:
            print(f"[NEW RECORD] Successfully DOUBLED the profit! New Best: {current_profit} USD")
            best_profit = current_profit
            write_txt('best_profit.txt', best_profit)
            shutil.copy(CURRENT_EA, BEST_EA)
            write_txt('FINAL_RESULTS_REPORT.txt', report_data['raw_text'])
            push_git(f"Cycle {cycle}: Doubled Profit to {best_profit} USD on week {f_date}")
            base_code = read_txt(CURRENT_EA)
        else:
            print(f"[INFO] Failed to double profit (Current: {current_profit}, Needed: {target_to_beat}). Keeping BEST bot.")
            base_code = read_txt(BEST_EA)
            
        # 7. توليد كود جديد
        print("[AI] Generating new ultra-aggressive code...")
        new_code = generate_code(plan, lessons, base_code)
        
        if new_code:
            new_code = re.sub(r'```mql5|```', '', new_code).strip()
            if len(new_code) > 250:
                write_txt(CURRENT_EA, new_code)
                print("[SUCCESS] Code updated for next cycle.")
            else:
                print("[WARN] AI code too short. Reverting to BEST.")
                shutil.copy(BEST_EA, CURRENT_EA)
        else:
            print("[WARN] AI failed to generate code. Reverting to BEST.")
            shutil.copy(BEST_EA, CURRENT_EA)
            
        time.sleep(10)

if __name__ == "__main__":
    main_loop()
