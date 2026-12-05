#property strict

//--- Settings
input int    MaxSpreadPoints=35;
input double RiskPerTradePct=15.0;
input int    MaxConcurrent=3;
#define EXPERT_MAGIC   999888
#define MAX_DEVIATION  10
#define FILLING_TYPE   ORDER_FILLING_IOC

enum ENUM_MARKET_REGIME{REGIME_TREND,REGIME_RANGE,REGIME_VOLATILE,REGIME_DEAD};

double lastTickPrice=0;
ulong  lastTickTime=0;
int    tickVelocity=0;

//+------------------------------------------------------------------+
//| Expert initialization                                            |
//+------------------------------------------------------------------+
int OnInit(){ return(INIT_SUCCEEDED); }

//+------------------------------------------------------------------+
//| Market regime detection                                          |
//+------------------------------------------------------------------+
ENUM_MARKET_REGIME DetectMarketRegime()
{
   int hATR=iATR(_Symbol,PERIOD_M1,14);
   double atr[];
   ArraySetAsSeries(atr,true);
   if(CopyBuffer(hATR,0,0,3,atr)<3){ IndicatorRelease(hATR); return(REGIME_DEAD); }
   IndicatorRelease(hATR);
   if(SymbolInfoInteger(_Symbol,SYMBOL_SPREAD)>MaxSpreadPoints) return(REGIME_DEAD);
   if(atr[0]>atr[1]*1.35)   return(REGIME_VOLATILE);
   if(MathAbs(atr[0]-atr[2])>_Point*50) return(REGIME_TREND);
   return(REGIME_RANGE);
}

//+------------------------------------------------------------------+
//| Lot calculation with compounding                                 |
//+------------------------------------------------------------------+
double CalcLot(int slPoints)
{
   double bal=AccountInfoDouble(ACCOUNT_BALANCE);
   double eq =AccountInfoDouble(ACCOUNT_EQUITY);
   double base=MathMin(bal,eq);
   double tickVal=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE);
   if(tickVal<=0||slPoints<=0) return(0.01);
   double riskMoney=base*RiskPerTradePct/100.0;
   double lot=riskMoney/(slPoints*tickVal);
   double minLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double stepLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
   lot=MathFloor(lot/stepLot)*stepLot;
   return(MathMax(minLot,MathMin(maxLot,NormalizeDouble(lot,2))));
}

//+------------------------------------------------------------------+
//| Send order (Buy)                                                 |
//+------------------------------------------------------------------+
bool SendBuy(double lot,double price,double sl,double tp,string com)
{
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req);
   req.action=TRADE_ACTION_DEAL; req.symbol=_Symbol; req.volume=lot;
   req.type=ORDER_TYPE_BUY; req.price=price; req.sl=sl; req.tp=tp;
   req.deviation=MAX_DEVIATION; req.magic=EXPERT_MAGIC; req.comment=com;
   req.type_filling=FILLING_TYPE;
   return(OrderSend(req,res));
}

//+------------------------------------------------------------------+
//| Send order (Sell)                                                |
//+------------------------------------------------------------------+
bool SendSell(double lot,double price,double sl,double tp,string com)
{
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req);
   req.action=TRADE_ACTION_DEAL; req.symbol=_Symbol; req.volume=lot;
   req.type=ORDER_TYPE_SELL; req.price=price; req.sl=sl; req.tp=tp;
   req.deviation=MAX_DEVIATION; req.magic=EXPERT_MAGIC; req.comment=com;
   req.type_filling=FILLING_TYPE;
   return(OrderSend(req,res));
}

//+------------------------------------------------------------------+
//| Modify SL/TP                                                     |
//+------------------------------------------------------------------+
bool ModifyPos(ulong ticket,double sl,double tp)
{
   MqlTradeRequest req; MqlTradeResult res; ZeroMemory(req);
   req.action=TRADE_ACTION_SLTP; req.position=ticket; req.sl=sl; req.tp=tp;
   req.magic=EXPERT_MAGIC;
   return(OrderSend(req,res));
}

//+------------------------------------------------------------------+
//| Manage trailing & breakeven                                      |
//+------------------------------------------------------------------+
void ManageTB(double ask,double bid)
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong ticket=PositionGetTicket(i);
      if(!PositionSelectByTicket(ticket)) continue;
      double open=PositionGetDouble(POSITION_PRICE_OPEN);
      double sl=PositionGetDouble(POSITION_SL);
      double tp=PositionGetDouble(POSITION_TP);
      long   type=PositionGetInteger(POSITION_TYPE);
      if(type==POSITION_TYPE_BUY && (bid-open)>35*_Point)
      {
         double newSL=NormalizeDouble(bid-20*_Point,_Digits);
         if(newSL>sl) ModifyPos(ticket,newSL,tp);
      }
      else if(type==POSITION_TYPE_SELL && (open-ask)>35*_Point)
      {
         double newSL=NormalizeDouble(ask+20*_Point,_Digits);
         if(newSL<sl || sl==0) ModifyPos(ticket,newSL,tp);
      }
   }
}

//+------------------------------------------------------------------+
//| Tick handler                                                     |
//+------------------------------------------------------------------+
void OnTick()
{
   double ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID);
   ulong now=GetTickCount64();

   if(now-lastTickTime<1000) tickVelocity++; else { tickVelocity=1; lastTickTime=now; }

   ManageTB(ask,bid);
   if(PositionsTotal()>=MaxConcurrent) return;

   ENUM_MARKET_REGIME regime=DetectMarketRegime();
   if(regime==REGIME_DEAD) return;

   int hFast=iMA(_Symbol,PERIOD_M1,3,0,MODE_EMA,PRICE_CLOSE);
   int hSlow=iMA(_Symbol,PERIOD_M1,8,0,MODE_EMA,PRICE_CLOSE);
   int hRSI =iRSI(_Symbol,PERIOD_M1,5,PRICE_CLOSE);
   double emaFast[],emaSlow[],rsi[];
   ArraySetAsSeries(emaFast,true); ArraySetAsSeries(emaSlow,true); ArraySetAsSeries(rsi,true);
   CopyBuffer(hFast,0,0,2,emaFast); CopyBuffer(hSlow,0,0,2,emaSlow); CopyBuffer(hRSI,0,0,2,rsi);
   IndicatorRelease(hFast); IndicatorRelease(hSlow); IndicatorRelease(hRSI);

   int sl=80,tp=120;
   double lot=CalcLot(sl);

   if(regime==REGIME_TREND||regime==REGIME_VOLATILE)
   {
      if(emaFast[0]>emaSlow[0] && emaFast[1]<=emaSlow[1] && tickVelocity>=3 && rsi[0]<75)
         SendBuy(lot,ask,ask-sl*_Point,ask+tp*_Point,"Trend_Buy");
      else if(emaFast[0]<emaSlow[0] && emaFast[1]>=emaSlow[1] && tickVelocity>=3 && rsi[0]>25)
         SendSell(lot,bid,bid+sl*_Point,bid-tp*_Point,"Trend_Sell");
   }
   else if(regime==REGIME_RANGE)
   {
      if(rsi[0]<20 && ask>lastTickPrice)
         SendBuy(lot,ask,ask-sl*_Point,ask+tp*_Point,"Range_Buy");
      else if(rsi[0]>80 && bid<lastTickPrice)
         SendSell(lot,bid,bid+sl*_Point,bid-tp*_Point,"Range_Sell");
   }

   lastTickPrice=(ask+bid)/2.0;
}