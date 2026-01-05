import streamlit as st
import pandas as pd
import yfinance as yf
import requests
import time

# --- Configuration & Constants ---
st.set_page_config(page_title="Mover Watch Dashboard", layout="wide")

COINGECKO_API_URL = "https://api.coingecko.com/api/v3/coins/markets"

# A list of popular ETFs (Same list as your etf-mover-watch project)
ETF_TICKERS = [
    "SPY", "IVV", "VOO", "VTI", "QQQ", "VEA", "VTV", "IEFA", "BND", "AGG",
    "VUG", "IJR", "IWF", "IJH", "VIG", "GLD", "VWO", "VXUS", "IWM", "VNQ",
    "BSV", "VGT", "CSPS", "VCIT", "TIP", "BNDX", "LQD", "SCHX", "SCHD", "VCSH",
    "IVW", "XLK", "SPLG", "XLE", "XLF", "ITOT", "SCHF", "MBB", "IEMG", "VGK",
    "GOVT", "SHV", "TLT", "XLV", "MUB", "IGSB", "SCHB", "XLY", "VMBS", "IEF",
    "EFA", "VBR", "VV", "IXUS", "USMV", "BIL", "SCHA", "XLC", "VGSH", "VTEB",
    "DIA", "SHY", "EMB", "RSP", "SDY", "HYG", "XLI", "IWB", "JPST", "GDX",
    "XLP", "SCHP", "IAU", "SLV", "MDY", "SGOV", "IUSB", "SPYG", "VHT", "BIV",
    "ESGU", "QUAL", "IGIB", "SPYV", "EFV", "VTIP", "SPSB", "IWR", "ACWI", "VYM",
    "XLB", "DVY", "STIP", "COWZ", "MTUM", "VLUE", "XOP", "KRE", "XBI", "SMH",
    "ARKK", "ARKG", "TAN", "ICLN", "PBW", "LIT", "URA", "BOTZ", "CIBR", "SKYY",
    "HACK", "IPAY", "FINX", "SNSR", "ROBO", "ARKF", "ARKW", "BLOK", "GBTC", "BITO",
    "GLDM", "PPLT", "PALL", "SLV", "USO", "UNG", "DBC", "PDBC", "CORN", "WEAT",
    "SOXX", "SOXL", "SOXS", "TQQQ", "SQQQ", "SPXU", "UPRO", "LABU", "LABD", "YINN",
    "YANG", "BOIL", "KOLD", "NUGT", "DUST", "JNUG", "JDST", "UVXY", "VIXY", "SVXY",
    "TMF", "TMV", "ERX", "ERY", "FAS", "FAZ", "TECL", "TECS", "DRN", "DRV",
    "NRGU", "NRGD", "GUSH", "DRIP", "NAIL", "CURE", "TZA", "TNA", "URTY", "SRTY",
    "MIDU", "SPXS", "SPXL", "SSO", "SDS", "QID", "QLD", "PSQ", "DOG", "SH",
    "EFX", "EEM", "FXI", "MCHI", "KWEB", "EWJ", "EWZ", "INDA", "RSX", "EWY",
    "EWT", "EWG", "EWU", "EWL", "EWC", "EWA", "EWW", "TUR", "THD", "EPHE",
    "EZA", "ECH", "EPU", "GREK", "NORW", "EDEN", "EFNL", "ENZL", "EIDO", "VNM"
]

# --- Helper Functions ---

@st.cache_data(ttl=600)  # Cache for 10 minutes
def fetch_crypto_data():
    """Fetches top crypto data from CoinGecko."""
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 100,
        "page": 1,
        "sparkline": "true",
        "price_change_percentage": "24h"
    }
    try:
        response = requests.get(COINGECKO_API_URL, params=params)
        response.raise_for_status()
        data = response.json()
        
        # Normalize data for dataframe
        df = pd.DataFrame(data)
        df = df[['name', 'symbol', 'current_price', 'price_change_percentage_24h', 'market_cap', 'sparkline_in_7d']]
        df['symbol'] = df['symbol'].str.upper()
        return df
    except Exception as e:
        st.error(f"Error fetching Crypto data: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=3600) # Cache for 1 hour (ETF data updates slower)
def fetch_etf_data():
    """Fetches ETF data from Yahoo Finance."""
    # Download batch data for 5 days (to ensure we get the last 2 trading days)
    data = yf.download(ETF_TICKERS, period="5d", progress=False)
    
    if data.empty or 'Close' not in data:
        return pd.DataFrame()

    closes = data['Close']
    
    # Get latest valid close and previous close
    latest_close = closes.iloc[-1]
    prev_close = closes.iloc[-2]
    
    percent_changes = ((latest_close - prev_close) / prev_close) * 100
    percent_changes = percent_changes.dropna()
    
    df = pd.DataFrame({
        'symbol': percent_changes.index,
        'price': latest_close[percent_changes.index],
        'change_percent': percent_changes.values
    })
    
    return df

# --- UI Layout ---

st.title("🚀 Mover Watch Dashboard")
st.write("Live-ish tracking of top movers in Crypto and US ETFs.")

tab1, tab2 = st.tabs(["💎 Crypto", "📈 ETFs"])

# --- Crypto Tab ---
with tab1:
    st.header("Top Crypto Movers (24h)")
    if st.button("Refresh Crypto Data"):
        st.cache_data.clear()
        st.rerun()

    with st.spinner("Fetching CoinGecko data..."):
        crypto_df = fetch_crypto_data()
    
    if not crypto_df.empty:
        # Sort by absolute change to find biggest movers (both up and down)
        crypto_df['abs_change'] = crypto_df['price_change_percentage_24h'].abs()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Top Gainers 🟢")
            gainers = crypto_df.sort_values('price_change_percentage_24h', ascending=False).head(10)
            st.dataframe(
                gainers[['name', 'symbol', 'current_price', 'price_change_percentage_24h']].style.format({
                    'current_price': "${:.2f}",
                    'price_change_percentage_24h': "+{:.2f}%"
                })
            )

        with col2:
            st.subheader("Top Losers 🔴")
            losers = crypto_df.sort_values('price_change_percentage_24h', ascending=True).head(10)
            st.dataframe(
                losers[['name', 'symbol', 'current_price', 'price_change_percentage_24h']].style.format({
                    'current_price': "${:.2f}",
                    'price_change_percentage_24h': "{:.2f}%"
                })
            )
            
        st.subheader("Full List (Top 100 Market Cap)")
        st.dataframe(
            crypto_df[['name', 'symbol', 'current_price', 'price_change_percentage_24h', 'market_cap']],
            column_config={
                "current_price": st.column_config.NumberColumn("Price", format="$%.2f"),
                "price_change_percentage_24h": st.column_config.NumberColumn("24h Change", format="%.2f%%"),
                "market_cap": st.column_config.NumberColumn("Market Cap", format="$%d"),
            },
            hide_index=True
        )

# --- ETF Tab ---
with tab2:
    st.header("Top ETF Movers (Last Trading Day)")
    st.info(f"Tracking {len(ETF_TICKERS)} popular US ETFs.")
    
    if st.button("Refresh ETF Data"):
        st.cache_data.clear()
        st.rerun()

    with st.spinner("Fetching Yahoo Finance data..."):
        etf_df = fetch_etf_data()

    if not etf_df.empty:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Top Gainers 🟢")
            etf_gainers = etf_df.sort_values('change_percent', ascending=False).head(10)
            st.dataframe(
                etf_gainers[['symbol', 'price', 'change_percent']].style.format({
                    'price': "${:.2f}",
                    'change_percent': "+{:.2f}%"
                }),
                hide_index=True
            )

        with col2:
            st.subheader("Top Losers 🔴")
            etf_losers = etf_df.sort_values('change_percent', ascending=True).head(10)
            st.dataframe(
                etf_losers[['symbol', 'price', 'change_percent']].style.format({
                    'price': "${:.2f}",
                    'change_percent': "{:.2f}%"
                }),
                hide_index=True
            )
            
        st.subheader("Sector/Strategy Heatmap (Coming Soon)")
        st.write("Visualizations for sector performance will go here.")
