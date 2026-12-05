import os
import re
import subprocess
import shutil
import MetaTrader5 as mt5
import datetime

MT5_PATH = r'C:\MT5\terminal64.exe'
METAEDITOR_PATH = r'C:\MT5\metaeditor64.exe'
EXPERTS_DIR = r'C:\MT5\MQL5\Experts'

def download_history(symbol, f_date, t_date):
    """يقوم بتسجيل الدخول وتحميل البيانات التاريخية للأسبوع المختار"""
    print(f"[MT5] Downloading history for {symbol} from {f_date} to {t_date}...")
    
    # تهيئة الاتصال
    if not mt5.initialize(path=MT5_PATH):
        print(f"[MT5 ERROR] initialize() failed, error code = {mt5.last_error()}")
        return False

    # تسجيل الدخول (يقرأ من متغيرات البيئة)
    login = int(os.environ.get('MT5_LOGIN', '0'))
    password = os.environ.get('MT5_PASSWORD', '')
    server = os.environ.get('MT5_SERVER', '')
    
    authorized = mt5.login(login=login, password=password, server=server)
    if not authorized:
        print(f"[MT5 ERROR] login failed, error code = {mt5.last_error()}")
        mt5.shutdown()
        return False

    # تحويل التواريخ
    dt_from = datetime.datetime.strptime(f_date, '%Y.%m.%d')
    dt_to = datetime.datetime.strptime(t_date, '%Y.%m.%d')
    
    # طلب الداتا (بيجبر المنصة تنزلها من السيرفر)
    rates = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M1, dt_from, dt_to)
    
    mt5.shutdown()
    
    if rates is None or len(rates) == 0:
        print(f"[MT5 WARNING] No data received for this period.")
        return False
        
    print(f"[MT5 SUCCESS] Downloaded {len(rates)} bars.")
    return True

def compile_ea(mq5_file_name):
    # ... (باقي الكود زي ما هو)
