#property strict
#include <Trade\Trade.mqh>
CTrade tr;

//--- input parameters
input double  RiskPct        = 1.0;      // percent of equity per trade
input int     MaxSpreadPips  = 20;       // max spread allowed
input int     MaxPositions   = 3;        // max concurrent positions
input int     Leverage       = 3000;     // leverage
input double  BaseDeposit    = 10.0;     // initial deposit

//--- constants
const int MAGIC = 987654;

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
   tr.SetTypeFillingBySymbol(_Symbol);
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
//| Calculate lot size with risk management                         |
//+------------------------------------------------------------------+
double CalcLot(int slPoints)
  {
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double riskMoney = equity*RiskPct/100.0;
   double tickVal  = SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   if(slPoints<=0||tickVal<=0) return(0.01);
   double lot = riskMoney/(slPoints*tickVal);
   double minLot = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double stepLot= SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   lot = MathFloor(lot/stepLot)*stepLot;
   return(MathMax(minLot,NormalizeDouble(lot,2)));
  }

//+------------------------------------------------------------------+
//| Send market order                                                |
//+------------------------------------------------------------------+
bool SendOrder(ENUM_ORDER_TYPE type,double price,int slPoints,int tpPoints,string comment)
  {
   double sl=price-(type==ORDER_TYPE_BUY?slPoints*_Point:-slPoints*_Point);
   double tp=price+(type==ORDER_TYPE_BUY?tpPoints*_Point:-tpPoints*_Point);
   return(tr.OrderSend(_Symbol,type,CalcLot(slPoints),price,MAX_DEVIATION,sl,tp,comment));
  }

//+------------------------------------------------------------------+
//| Trailing stop (instant)                                         |
//+------------------------------------------------------------------+
void Trailing()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong ticket=PositionGetTicket(i);
      if(!PositionSelectByTicket(ticket)) continue;
      double open=PositionGetDouble(POSITION_PRICE_OPEN);
      double profit=PositionGetDouble(POSITION_PROFIT);
      ENUM_ORDER_TYPE type=PositionGetInteger(POSITION_TYPE);
      if(type==ORDER_TYPE_BUY && profit>50*_Point)
        {
         double newSL=open+20*_Point;
         if(newSL>PositionGetDouble(POSITION_SL)) tr.PositionModify(ticket,newSL,PositionGetDouble(POSITION_TP));
        }
      else if(type==ORDER_TYPE_SELL && profit>50*_Point)
        {
         double newSL=open-20*_Point;
         if(newSL<PositionGetDouble(POSITION_SL)) tr.PositionModify(ticket,newSL,PositionGetDouble(POSITION_TP));
        }
     }
  }

//+------------------------------------------------------------------+
//| Tick handler                                                    |
//+------------------------------------------------------------------+
void OnTick()
  {
   if(PositionsTotal()>=MaxPositions) return;
   double spread=SymbolInfoDouble(_Symbol,SYMBOL_SPREAD)/_Point;
   if(spread>MaxSpreadPips) return;

   //--- indicators
   double emaFast  = iMA(_Symbol,PERIOD_M1,3,0,MODE_EMA,PRICE_CLOSE,0);
   double emaSlow  = iMA(_Symbol,PERIOD_M1,8,0,MODE_EMA,PRICE_CLOSE,0);
   double emaFastPrev=iMA(_Symbol,PERIOD_M1,3,0,MODE_EMA,PRICE_CLOSE,1);
   double emaSlowPrev=iMA(_Symbol,PERIOD_M1,8,0,MODE_EMA,PRICE_CLOSE,1);
   double rsi      = iRSI(_Symbol,PERIOD_M1,14,PRICE_CLOSE,0);
   double rsiPrev  = iRSI(_Symbol,PERIOD_M1,14,PRICE_CLOSE,1);
   double high5    = iHigh(_Symbol,PERIOD_M1,5);
   double low5     = iLow (_Symbol,PERIOD_M1,5);
   double atr      = iATR(_Symbol,PERIOD_M1,14,0);
   double price    = SymbolInfoDouble(_Symbol,SYMBOL_BID);
   static double lastPrice=price;

   int slPts=80, tpPts=120;

   //--- Trend engine
   if(emaFast>emaSlow && emaFastPrev<=emaSlowPrev)
     {
      if(price>lastPrice) SendOrder(ORDER_TYPE_BUY,price,slPts,tpPts,"Trend_Buy");
     }
   else if(emaFast<emaSlow && emaFastPrev>=emaSlowPrev)
     {
      if(price<lastPrice) SendOrder(ORDER_TYPE_SELL,price,slPts,tpPts,"Trend_Sell");
     }

   //--- Range engine (RSI extremes)
   if(rsi<20 && price>lastPrice) SendOrder(ORDER_TYPE_BUY,price,slPts,tpPts,"Range_Buy");
   if(rsi>80 && price<lastPrice) SendOrder(ORDER_TYPE_SELL,price,slPts,tpPts,"Range_Sell");

   //--- Breakout engine (price beyond 5-bar high/low)
   if(price>high5 && price>lastPrice) SendOrder(ORDER_TYPE_BUY,price,slPts,tpPts,"Breakout_Buy");
   if(price<low5 && price<lastPrice)  SendOrder(ORDER_TYPE_SELL,price,slPts,tpPts,"Breakout_Sell");

   //--- Liquidity Sweep (sudden 1% jump)
   if(MathAbs(price-lastPrice)/lastPrice>0.01)
     {
      if(price>lastPrice) SendOrder(ORDER_TYPE_BUY,price,slPts,tpPts,"Sweep_Buy");
      else SendOrder(ORDER_TYPE_SELL,price,slPts,tpPts,"Sweep_Sell");
     }

   //--- News Spike (high ATR)
   if(atr>1.5*_Point)
     {
      if(rsi<50) SendOrder(ORDER_TYPE_BUY,price,slPts,tpPts,"News_Buy");
      else SendOrder(ORDER_TYPE_SELL,price,slPts,tpPts,"News_Sell");
     }

   lastPrice=price;
   Trailing();
  }