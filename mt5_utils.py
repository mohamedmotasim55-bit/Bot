import os
import re
import subprocess
import shutil

MT5_PATH = r'C:\MT5\terminal64.exe'
METAEDITOR_PATH = r'C:\MT5\metaeditor64.exe'
EXPERTS_DIR = r'C:\MT5\MQL5\Experts'

def compile_ea(mq5_file_name):
    os.makedirs(EXPERTS_DIR, exist_ok=True)
    
    mq5_path = os.path.join(EXPERTS_DIR, mq5_file_name)
    log_path = os.path.join(EXPERTS_DIR, mq5_file_name.replace('.mq5', '.log'))
    
    # --- مسح السجل القديم لتسريع عملية الترجمة ---
    if os.path.exists(log_path):
        try:
            os.remove(log_path)
        except Exception:
            pass
    # ---------------------------------------------

    if not os.path.exists(mq5_file_name):
        return False, "File not found"

    shutil.copy(mq5_file_name, mq5_path)
    subprocess.run([METAEDITOR_PATH, '/compile:' + mq5_path, '/log'], check=False)
    
    if os.path.exists(log_path):
        raw = open(log_path, 'rb').read()
        log_text = raw.decode('utf-16' if b'\x00' in raw else 'utf-8', errors='ignore')
        if '0 errors' in log_text:
            return True, log_text
        return False, log_text
    return False, "No log generated"

def read_report(report_path):
    if not os.path.exists(report_path):
        return None
    
    raw = open(report_path, 'rb').read()
    html = raw.decode('utf-16' if b'\x00' in raw else 'utf-8', errors='ignore')
    text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html))
    
    mp = re.search(r'Total Net Profit\s*([-\d\.,]+)', text)
    prof = float(mp.group(1).replace(',', '')) if mp else 0.0
    
    mt = re.search(r'Total Trades\s*(\d+)', text)
    tr = int(mt.group(1)) if mt else 0
    
    mw = re.search(r'Profit Trades[^\(]*\(([\d\.]+)%', text)
    wr = float(mw.group(1)) if mw else 0.0
    
    md = re.search(r'Drawdown[^\(]*\(([\d\.]+)%', text)
    dd = float(md.group(1)) if md else 100.0
    
    return {"profit": prof, "trades": tr, "win_rate": wr, "drawdown": dd, "raw_text": text[:3000]}

def run_backtest(ini_file, report_file):
    if os.path.exists(report_file):
        os.remove(report_file)
    
    subprocess.run([MT5_PATH, '/portable', '/config:' + ini_file], check=False)
    return read_report(report_file)
