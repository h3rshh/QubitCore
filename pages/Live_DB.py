import streamlit as st
from db import run_select

st.set_page_config(page_title="Live Database", layout="wide")
st.title("Live Database Viewer")

auto = st.checkbox("Auto-refresh (3s)", value=False)
tables = ["Users", "Qubits", "Quantum_Gates", "Quantum_Circuits", "Circuit_Gates", "Simulations", "Results"]

for t in tables:
    st.subheader(t)
    try:
        df = run_select(f"SELECT * FROM {t} ORDER BY id DESC")
        st.dataframe(df)
    except Exception as e:
        st.error(f"Error reading {t}: {e}")

if auto:
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=3000, key="live_db_refresh")
