import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from whatsapp_api_client_python import API
import time

# --- 1. WHATSAPP CONFIG ---
ID_INSTANCE = '7107561805' 
API_TOKEN_INSTANCE = '4e5c76208dd54e20a349f5021f0e19f15f4b906caa0a4e4686'
YOUR_PHONE = '972525974828' 
greenAPI = API.GreenApi(ID_INSTANCE, API_TOKEN_INSTANCE)

# --- 2. UI SETUP ---
st.set_page_config(layout="wide", page_title="Standard Pro Terminal")
st.title("🛡️ Standard Pro Terminal")

# --- 3. SIDEBAR CONTROLS ---
with st.sidebar:
    st.header("Terminal Control")
    ticker = st.text_input("Stock Symbol:", "AAPL").upper()
    timeframe = st.selectbox("Interval:", ["5m", "1h", "1d", "1w"], index=2)
    
    tf_map = {
        "5m": {"p": "5d", "i": "5m"},
        "1h": {"p": "1mo", "i": "60m"},
        "1d": {"p": "2y", "i": "1d"},
        "1w": {"p": "max", "i": "1wk"}
    }
    
    st.write("---")
    # Quick fetch for current price
    price_fetch = yf.download(ticker, period="1d", interval="1m")
    current_market_price = float(price_fetch['Close'].iloc[-1]) if not price_fetch.empty else 100.0
    
    st.subheader("Set Target Price")
    target_price = st.number_input("Alert at price ($):", 
                                   value=current_market_price, 
                                   format="%.2f", 
                                   step=0.01)
    
    monitor_on = st.checkbox("Enable Live WhatsApp Alert")
    
    if st.button("Reset to Market Price"):
        st.rerun()

# --- 4. DATA FETCHING ---
data = yf.download(ticker, period=tf_map[timeframe]["p"], interval=tf_map[timeframe]["i"])

if not data.empty:
    df = data.reset_index()
    df.columns = [col[0] if isinstance(col, tuple) else col for col in df.columns]
    x_axis = df['Date'] if 'Date' in df.columns else df['Datetime']
    
    # --- 5. THE CHART (PLOTLY STANDARD) ---
    fig = go.Figure()

    # Standard Candlesticks
    fig.add_trace(go.Candlestick(
        x=x_axis,
        open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name="Price"
    ))

    # The Target Line
    fig.add_hline(y=target_price, 
                 line_dash="dash", 
                 line_color="#00f2fe", 
                 line_width=3,
                 annotation_text=f"TARGET: ${target_price:.2f}",
                 annotation_position="top right")

    # Layout Styling
    fig.update_layout(
        template="plotly_dark",
        height=750,
        xaxis_rangeslider_visible=False,
        paper_bgcolor="#131722",
        plot_bgcolor="#131722",
        # הוספת קווי כוונת עדינים (Crosshairs) לדיוק
        hovermode="x unified"
    )

    # הצגת הגרף עם תפריט מלא (DisplayModeBar=True)
    st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': True})

    # --- 6. ALERT LOGIC ---
    last_p = float(df['Close'].iloc[-1])
    col1, col2 = st.columns(2)
    col1.metric("Live Price", f"${last_p:.2f}")
    col2.metric("Target Level", f"${target_price:.2f}", delta=f"{last_p - target_price:.2f}")

    if monitor_on and target_price > 0:
        if last_p >= target_price:
            st.success("🎯 TARGET REACHED!")
            msg = f"TRADE ALERT: {ticker} breakout at {last_p:.2f}! Target: {target_price:.2f}"
            greenAPI.sending.sendMessage(f"{YOUR_PHONE}@c.us", msg)
            # Pausing to prevent message flood
            st.warning("Alert sent. Monitoring paused.")
            st.stop()
        else:
            st.info(f"Scanning {ticker}... Standing by for ${target_price:.2f}")

# Auto-refresh loop
if monitor_on:
    time.sleep(30)
    st.rerun()