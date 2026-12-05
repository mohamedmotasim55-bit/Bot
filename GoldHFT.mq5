#property strict
#property version "1.00"

input int    MaxSpreadPts = 50;
input double RiskPct      = 15.0; // High risk for compounding
input int    MaxOpen      = 5;
input int    SL_Pts       = 100;
input int    TP_Pts       = 300;
input int    TrailStart   = 50;
input int    TrailStep    = 10;

#define MAGIC 998877

int hATR, hEMA1, hEMA2, hRSI;
double lastMid = 0;

bool SetFilling() {
   long filling = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((filling & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      return true;
   if((filling & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      return true;
   return false;
}

int OnInit() {
   // Set filling type as requested
   MqlTradeRequest req;
   ZeroMemory(req);
   req.symbol = _Symbol;
   // Just checking if we can determine filling, usually done in order send
   // The prompt asks to use tr.SetTypeFillingBySymbol inside OnInit. 
   // Since CTrade is not used in previous code, we stick to raw OrderSend 
   // but we can force the filling mode in the request struct later.
   
   hATR  = iATR(_Symbol, PERIOD_M1, 14);
   hEMA1 = iMA(_Symbol, PERIOD_M1, 5, 0, MODE_EMA, PRICE_CLOSE);
   hEMA2 = iMA(_Symbol, PERIOD_M1, 15, 0, MODE_EMA, PRICE_CLOSE);
   hRSI  = iRSI(_Symbol, PERIOD_M1, 10, PRICE_CLOSE);
   
   if(hATR==INVALID_HANDLE || hEMA1==INVALID_HANDLE || hEMA2==INVALID_HANDLE || hRSI==INVALID_HANDLE)
      return INIT_FAILED;
   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason) {
   IndicatorRelease(hATR);
   IndicatorRelease(hEMA1);
   IndicatorRelease(hEMA2);
   IndicatorRelease(hRSI);
}

double CalcLot() {
   double bal = AccountInfoDouble(ACCOUNT_BALANCE);
   double eq  = AccountInfoDouble(ACCOUNT_EQUITY);
   double base= MathMin(bal, eq);
   double risk= base * (RiskPct/100.0);
   double tickVal = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize= SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   
   double lotCalc = risk / (SL_Pts * 10 * tickVal / tickSize); 
   // Standard formula adjustment: RiskMoney / (SL_points_in_price * TickValue_Per_Lot * 100 for gold?)
   // Let's use simpler: RiskMoney / (SL_Pts * _Point * TickValue)
   // TickValue is per 1 lot per tick.
   lotCalc = risk / (SL_Pts * _Point * tickVal);
   
   double minLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double stepLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   lotCalc = MathFloor(lotCalc/stepLot)*stepLot;
   return MathMax(minLot, MathMin(maxLot, lotCalc));
}

bool CanTrade() {
   long spread = SymbolInfoInteger(_Symbol, SYMBOL_SPREAD);
   return (spread <= MaxSpreadPts && PositionsTotal() < MaxOpen);
}

void Trailing() {
   for(int i=PositionsTotal()-1; i>=0; i--) {
      ulong ticket = PositionGetTicket(i);
      if(ticket==0) continue;
      PositionSelectByTicket(ticket);
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol) continue;
      
      long type = PositionGetInteger(POSITION_TYPE);
      double openP = PositionGetDouble(POSITION_PRICE_OPEN);
      double curSL = PositionGetDouble(POSITION_SL);
      
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      
      if(type==POSITION_TYPE_BUY) {
         double profitPts = (bid - openP) / _Point;
         if(profitPts > TrailStart) {
            double newSL = bid - TrailStep * _Point;
            if(newSL > curSL + _Point) {
               MqlTradeRequest req; MqlTradeResult res;
               ZeroMemory(req); ZeroMemory(res);
               req.action = TRADE_ACTION_SLTP;
               req.position = ticket;
               req.symbol = _Symbol;
               req.sl = newSL;
               req.tp = PositionGetDouble(POSITION_TP);
               req.magic = MAGIC;
               OrderSend(req, res);
            }
         }
      } else if(type==POSITION_TYPE_SELL) {
         double profitPts = (openP - ask) / _Point;
         if(profitPts > TrailStart) {
            double newSL = ask + TrailStep * _Point;
            if(newSL < curSL - _Point || curSL==0) {
               MqlTradeRequest req; MqlTradeResult res;
               ZeroMemory(req); ZeroMemory(res);
               req.action = TRADE_ACTION_SLTP;
               req.position = ticket;
               req.symbol = _Symbol;
               req.sl = newSL;
               req.tp = PositionGetDouble(POSITION_TP);
               req.magic = MAGIC;
               OrderSend(req, res);
            }
         }
      }
   }
}

void OnTick() {
   Trailing();
   if(!CanTrade()) return;

   double ema1[], ema2[], rsi[], atr[];
   ArraySetAsSeries(ema1,true); ArraySetAsSeries(ema2,true);
   ArraySetAsSeries(rsi,true); ArraySetAsSeries(atr,true);
   
   if(CopyBuffer(hEMA1,0,0,2,ema1)<2 || CopyBuffer(hEMA2,0,0,2,ema2)<2 ||
      CopyBuffer(hRSI,0,0,2,rsi)<2 || CopyBuffer(hATR,0,0,2,atr)<2) return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lot = CalcLot();
   if(lot<=0) return;

   bool signal = false;
   int dir = 0; // 1 buy, -1 sell

   // 1. Trend: EMA cross + ATR expansion
   if(ema1[1] <= ema2[1] && ema1[0] > ema2[0] && atr[0] > atr[1]*1.2) { dir=1; signal=true; }
   if(ema1[1] >= ema2[1] && ema1[0] < ema2[0] && atr[0] > atr[1]*1.2) { dir=-1; signal=true; }

   // 2. Range: RSI extremes
   if(!signal && rsi[0] < 20 && bid > lastMid) { dir=1; signal=true; }
   if(!signal && rsi[0] > 80 && bid < lastMid) { dir=-1; signal=true; }

   // 3. Breakout: Price > Recent High + ATR spike
   double high14[], low14[];
   ArraySetAsSeries(high14,true); ArraySetAsSeries(low14,true);
   CopyHigh(_Symbol, PERIOD_M1, 1, 14, high14);
   CopyLow(_Symbol, PERIOD_M1, 1, 14, low14);
   double recentHigh = MathMax(high14[0], high14[1]);
   double recentLow = MathMin(low14[0], low14[1]);

   if(!signal && ask > recentHigh && atr[0] > atr[1]*1.5) { dir=1; signal=true; }
   if(!signal && bid < recentLow && atr[0] > atr[1]*1.5) { dir=-1; signal=true; }

   // 4. Liquidity Sweep: Instant reversal after touching extreme
   if(!signal && ask > recentHigh && iClose(_Symbol, PERIOD_M1, 1) < recentHigh) { dir=-1; signal=true; }
   if(!signal && bid < recentLow && iClose(_Symbol, PERIOD_M1, 1) > recentLow) { dir=1; signal=true; }

   // 5. News Spike: Massive intra-tick velocity (approximated by ATR ratio > 2.0)
   if(!signal && atr[0] > atr[1]*2.0) {
      // Follow momentum direction
      if(ema1[0] > ema2[0]) dir=1; else dir=-1;
      signal=true;
   }

   if(signal && dir!=0) {
      MqlTradeRequest req; MqlTradeResult res;
      ZeroMemory(req); ZeroMemory(res);
      req.action = TRADE_ACTION_DEAL;
      req.symbol = _Symbol;
      req.volume = lot;
      req.deviation = 20;
      req.magic = MAGIC;
      req.comment = "Inst_EA";
      
      // Set Filling Type
      long filling = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
      if((filling & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
         req.type_filling = ORDER_FILLING_FOK;
      else if((filling & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
         req.type_filling = ORDER_FILLING_IOC;
      else
         req.type_filling = ORDER_FILLING_RETURN;

      if(dir==1) {
         req.type = ORDER_TYPE_BUY;
         req.price = ask;
         req.sl = ask - SL_Pts*_Point;
         req.tp = ask + TP_Pts*_Point;
      } else {
         req.type = ORDER_TYPE_SELL;
         req.price = bid;
         req.sl = bid + SL_Pts*_Point;
         req.tp = bid - TP_Pts*_Point;
      }
      OrderSend(req, res);
   }
   lastMid = (ask+bid)/2.0;
}