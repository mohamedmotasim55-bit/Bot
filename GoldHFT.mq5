//+------------------------------------------------------------------+
//|                                                  GoldHFT.mq5     |
//+------------------------------------------------------------------+
#property strict

input double StartBalance = 1000.0;
input double TargetProfit = 150.0;
input int    MaxTrades    = 5;
input int    SL_Points    = 50;
input int    TP_Points    = 300;
input int    TrailStart   = 20;
input int    TrailDist    = 10;
input int    SpreadLimit  = 35;

#define MAGIC 20231027

ENUM_ORDER_TYPE_FILLING FillTypeSet = ORDER_FILLING_FOK;

int OnInit()
{
   // Set filling type dynamically per symbol requirements
   long fillingMode = SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((fillingMode & SYMBOL_FILLING_FOK) != 0)
      FillTypeSet = ORDER_FILLING_FOK;
   else if((fillingMode & SYMBOL_FILLING_IOC) != 0)
      FillTypeSet = ORDER_FILLING_IOC;
   else
      FillTypeSet = ORDER_FILLING_RETURN;

   if(!MQLInfoInteger(MQL_TRADE_ALLOWED))
      Alert("Trade not allowed");
   
   return(INIT_SUCCEEDED);
}

void OnDeinit(const int reason)
{
   // No indicators to release in this version
}

// Aggressive Compounding: Risk based on current equity vs initial
double GetLot()
{
   double balance = AccountInfoDouble(ACCOUNT_EQUITY);
   double tickVal = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize= SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickVal==0 || tickSize==0) return(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN));
   
   // Compounding factor: increases risk as profit accumulates towards target
   double profitPct = (balance - StartBalance) / StartBalance;
   double riskMultiplier = 1.0 + (profitPct * 5.0); // Aggressive curve
   if(riskMultiplier < 1.0) riskMultiplier = 1.0;
   if(riskMultiplier > 10.0) riskMultiplier = 10.0; // Cap at 10x initial risk

   double riskAmt = balance * 0.01 * riskMultiplier; // 1% base risk scaled
   double slValue = SL_Points * tickSize;
   double lot = riskAmt / (slValue / tickVal);
   
   double minLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxLot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   
   lot = MathFloor(lot/step)*step;
   return(MathMax(minLot, MathMin(maxLot, lot)));
}

void TrailingAll()
{
   for(int i=PositionsTotal()-1; i>=0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket==0 || PositionGetInteger(POSITION_MAGIC)!=MAGIC) continue;
      double op = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl = PositionGetDouble(POSITION_SL);
      long type = PositionGetInteger(POSITION_TYPE);
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
      double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      bool modify = false;
      double newSL = 0;
      
      if(type==POSITION_TYPE_BUY)
      {
         if(bid - op > TrailStart*_Point)
         {
            newSL = bid - TrailDist*_Point;
            if(sl==0 || newSL > sl + _Point) modify = true;
         }
      }
      else if(type==POSITION_TYPE_SELL)
      {
         if(op - ask > TrailStart*_Point)
         {
            newSL = ask + TrailDist*_Point;
            if(sl==0 || newSL < sl - _Point) modify = true;
         }
      }
      
      if(modify)
      {
         MqlTradeRequest req; ZeroMemory(req);
         MqlTradeResult res; ZeroMemory(res);
         req.action = TRADE_ACTION_SLTP;
         req.position = ticket;
         req.sl = newSL;
         req.tp = PositionGetDouble(POSITION_TP);
         req.symbol = _Symbol;
         req.type_filling = FillTypeSet;
         OrderSend(req, res);
      }
   }
}

void OnTick()
{
   TrailingAll();
   
   if(PositionsTotal() >= MaxTrades) return;
   if(SymbolInfoInteger(_Symbol, SYMBOL_SPREAD) > SpreadLimit) return;
   
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double lot = GetLot();
   if(lot==0) return;
   
   // Buffers for Indicators
   double ma[]; ArraySetAsSeries(ma,true);
   double atr[]; ArraySetAsSeries(atr,true);
   double rsi[]; ArraySetAsSeries(rsi,true);
   
   int hMA = iMA(_Symbol, PERIOD_M1, 5, 0, MODE_EMA, PRICE_CLOSE);
   int hATR = iATR(_Symbol, PERIOD_M1, 14);
   int hRSI = iRSI(_Symbol, PERIOD_M1, 7, PRICE_CLOSE);
   
   if(CopyBuffer(hMA,0,0,3,ma)<3) return;
   if(CopyBuffer(hATR,0,0,1,atr)<1) return;
   if(CopyBuffer(hRSI,0,0,1,rsi)<1) return;
   
   IndicatorRelease(hMA);
   IndicatorRelease(hATR);
   IndicatorRelease(hRSI);
   
   bool buySignal = false, sellSignal = false;
   int slPts = SL_Points;
   int tpPts = TP_Points;
   
   // 1. Trend Engine
   if(ma[0]>ma[1] && ma[1]>ma[2]) buySignal = true;
   else if(ma[0]<ma[1] && ma[1]<ma[2]) sellSignal = true;
   
   // 2. Range Engine (Rebound from extremes)
   if(!buySignal && !sellSignal)
   {
      if(rsi[0] < 20) buySignal = true;
      else if(rsi[0] > 80) sellSignal = true;
   }
   
   // 3. Breakout Engine (High Volatility)
   if(!buySignal && !sellSignal)
   {
      if(ask > (ma[2] + atr[2])) buySignal = true;
      else if(bid < (ma[2] - atr[2])) sellSignal = true;
   }
   
   // 4. Liquidity Sweep (Wick rejection)
   if(!buySignal && !sellSignal)
   {
      double lowPrev = iLow(_Symbol, PERIOD_M1, 1);
      double highPrev = iHigh(_Symbol, PERIOD_M1, 1);
      if(ask > highPrev) buySignal = true;
      if(bid < lowPrev) sellSignal = true;
   }
   
   // 5. News Spike (High Velocity)
   if(!buySignal && !sellSignal)
   {
      double chg = ask - iClose(_Symbol, PERIOD_M1, 1);
      if(MathAbs(chg) > atr[0]*2.0)
      {
         if(chg>0) buySignal = true;
         else sellSignal = true;
      }
   }
   
   if(buySignal)
   {
      MqlTradeRequest req; ZeroMemory(req);
      MqlTradeResult res; ZeroMemory(res);
      req.action = TRADE_ACTION_DEAL;
      req.symbol = _Symbol;
      req.volume = lot;
      req.type = ORDER_TYPE_BUY;
      req.price = ask;
      req.sl = ask - slPts*_Point;
      req.tp = ask + tpPts*_Point;
      req.magic = MAGIC;
      req.comment = "MultiEngine_Buy";
      req.type_filling = FillTypeSet;
      OrderSend(req, res);
   }
   else if(sellSignal)
   {
      MqlTradeRequest req; ZeroMemory(req);
      MqlTradeResult res; ZeroMemory(res);
      req.action = TRADE_ACTION_DEAL;
      req.symbol = _Symbol;
      req.volume = lot;
      req.type = ORDER_TYPE_SELL;
      req.price = bid;
      req.sl = bid + slPts*_Point;
      req.tp = bid - tpPts*_Point;
      req.magic = MAGIC;
      req.comment = "MultiEngine_Sell";
      req.type_filling = FillTypeSet;
      OrderSend(req, res);
   }
}