import streamlit as st
import json
import random
import pandas as pd
from db import run_select, run_write

st.set_page_config(page_title="Quantum Simulation App", layout="wide")
st.title("Quantum Simulation Database — Interactive Workflow")

st.markdown("Follow the steps below to create qubits, build circuits, add gates, run simulations, and view results.")

# Auto-refresh control
if st.checkbox("Auto-refresh page (useful for live demo)"):
    from streamlit_autorefresh import st_autorefresh
    st_autorefresh(interval=3000, key="autorefresh")  # every 3s

# Expanders: Step 1 .. Step 5 + Analytics + Report
with st.expander("Step 1 — Select or Create User", expanded=True):
    st.subheader("Users")

    # Show existing users
    users = run_select("SELECT id, username, role FROM Users ORDER BY id")
    st.dataframe(users)

    # Allow selecting an existing user
    if not users.empty:
        existing_usernames = users["username"].tolist()
        selected_user = st.selectbox(
            "Select existing user",
            existing_usernames,
            key="select_existing_user"
        )
        st.success(f"Current selected user: {selected_user}")
    else:
        selected_user = None
        st.info("No users available. Create one below.")

    st.write("---")
    st.write("Create new user")

    new_username = st.text_input("New username", key="new_username")
    new_role = st.selectbox(
        "Role",
        ["Researcher", "Student", "Admin"],
        index=1,
        key="new_role_selectbox"
    )

    if st.button("Create User"):
        q = "INSERT INTO Users (username, role) VALUES (?, ?)"
        res = run_write(q, (new_username, new_role))
        if res["status"] == "ok":
            st.success(f"User created with id {res['lastrowid']}")
        else:
            st.error(res["error"])


with st.expander("Step 2 — Create Qubit", expanded=False):
    st.subheader("Create Qubit")

    # Reload users to pick owner
    users = run_select("SELECT id, username FROM Users ORDER BY id")
    if users.empty:
        st.warning("Create a user first in Step 1.")
    else:
        user_map = {row["username"]: row["id"] for _, row in users.iterrows()}

        state = st.selectbox(
            "Qubit state",
            ["0", "1", "|+>", "|->", "|i>", "|-i>"],
            key="qubit_state_selectbox"
        )

        error_rate = st.slider(
            "Error rate",
            0.0, 1.0, 0.02, step=0.01,
            key="qubit_error_rate"
        )

        user_choice = st.selectbox(
            "Assign to user",
            list(user_map.keys()),
            key="assign_qubit_to_user_selectbox"
        )

        if st.button("Create qubit"):
            q = "INSERT INTO Qubits (state, error_rate, user_id) VALUES (?, ?, ?)"
            res = run_write(q, (state, error_rate, user_map[user_choice]))
            if res["status"] == "ok":
                st.success(f"Qubit created (id {res['lastrowid']}).")
            else:
                st.error(res["error"])

    st.write("Existing qubits")
    st.dataframe(run_select("SELECT * FROM Qubits ORDER BY id DESC"))


with st.expander("Step 3 — Create Circuit", expanded=False):
    st.subheader("Create Circuit")
    name = st.text_input("Circuit name")
    desc = st.text_area("Description")
    users = run_select("SELECT id, username FROM Users")
    user_map = {row['username']: row['id'] for _, row in users.iterrows()}
    user_choice = st.selectbox("Assign to user", list(user_map.keys()))
    if st.button("Create circuit"):
        q = "INSERT INTO Quantum_Circuits (name, description, user_id) VALUES (?, ?, ?)"
        res = run_write(q, (name, desc, user_map[user_choice]))
        if res.get("status") == "ok":
            st.success("Circuit created (id {}).".format(res.get("lastrowid")))
        else:
            st.error(res.get("error"))
    st.write("Existing circuits")
    st.dataframe(run_select("SELECT * FROM Quantum_Circuits ORDER BY id DESC"))

with st.expander("Step 4 — Add Gates to Circuit", expanded=False):
    st.subheader("Gates")
    st.write("Available gates")
    gates = run_select("SELECT id, gate_type, description FROM Quantum_Gates")
    st.dataframe(gates)
    st.write("Add new gate")
    new_gate = st.text_input("Gate type (e.g., Hadamard)")
    new_gate_desc = st.text_area("Gate description")
    if st.button("Create gate"):
        res = run_write("INSERT INTO Quantum_Gates (gate_type, description) VALUES (?, ?)", (new_gate, new_gate_desc))
        if res.get("status") == "ok":
            st.success("Gate added (id {}).".format(res.get("lastrowid")))
        else:
            st.error(res.get("error"))

    st.write("Add gate to a circuit (sequence position optional)")
    circuits = run_select("SELECT id, name FROM Quantum_Circuits")
    circuit_map = {row['name']: row['id'] for _, row in circuits.iterrows()}
    gate_map = {row['gate_type']: row['id'] for _, row in gates.iterrows()}
    if circuits.shape[0] > 0 and gates.shape[0] > 0:
        c_choice = st.selectbox("Circuit", list(circuit_map.keys()))
        g_choice = st.selectbox("Gate", list(gate_map.keys()))
        position = st.number_input("Position (1 = first)", min_value=1, value=1)
        if st.button("Add gate to circuit"):
            # We use position as part of primary key tuple; allow duplicates by trying insert with unique (circuit,gate,position)
            res = run_write(
                "INSERT INTO Circuit_Gates (circuit_id, gate_id, position) VALUES (?, ?, ?)",
                (circuit_map[c_choice], gate_map[g_choice], position)
            )
            if res.get("status") == "ok":
                st.success("Gate linked to circuit.")
            else:
                st.error(res.get("error"))
    else:
        st.info("Create circuits and gates first.")

    st.write("Circuit gate mapping")
    st.dataframe(run_select("SELECT * FROM Circuit_Gates ORDER BY circuit_id, position"))

with st.expander("Step 5 — Run Simulation", expanded=False):
    st.subheader("Run Simulation")
    circuits = run_select("SELECT id, name FROM Quantum_Circuits")
    if circuits.empty:
        st.info("Create a circuit first.")
    else:
        circuit_map = {row['name']: row['id'] for _, row in circuits.iterrows()}
        c_choice = st.selectbox("Select circuit", list(circuit_map.keys()))
        backend = st.selectbox("Backend", ["Qiskit_Aer", "IonQ", "Google", "AWS_Braket"])
        shots = st.number_input("Shots", min_value=1, value=1024, step=1)
        if st.button("Run simulation"):
            # Insert simulation row (raw SQL)
            insert_sim = "INSERT INTO Simulations (circuit_id, backend, shots, status) VALUES (?, ?, ?, 'Running')"
            res = run_write(insert_sim, (circuit_map[c_choice], backend, shots))
            if res.get("status") != "ok":
                st.error(res.get("error"))
            else:
                sim_id = res.get("lastrowid")
                # Mock a simulation: generate measurement counts that sum to shots
                # For two-state example produce two outcomes
                a = random.randint(0, shots)
                b = shots - a
                counts = {"00": a, "11": b}
                accuracy = round(random.uniform(70.0, 99.9), 2)
                # Save Results
                insert_res = "INSERT INTO Results (simulation_id, measurement_data, accuracy) VALUES (?, ?, ?)"
                r = run_write(insert_res, (sim_id, json.dumps(counts), accuracy))
                if r.get("status") == "ok":
                    # update simulation status
                    run_write("UPDATE Simulations SET status = 'Completed' WHERE id = ?", (sim_id,))
                    st.success(f"Simulation {sim_id} completed. Accuracy: {accuracy}%")
                    st.write("Measurement counts:")
                    st.json(counts)
                else:
                    st.error(r.get("error"))

with st.expander("View Results and Analysis", expanded=False):
    st.subheader("Filter and view results")
    sims = run_select("SELECT s.id, s.circuit_id, s.backend, s.shots, s.status, s.created_at, r.accuracy FROM Simulations s LEFT JOIN Results r ON r.simulation_id = s.id ORDER BY s.created_at DESC")
    st.dataframe(sims)
    sim_ids = sims["id"].tolist() if not sims.empty else []
    if sim_ids:
        sel = st.selectbox("Select simulation id for details", sim_ids)
        row = run_select(f"SELECT * FROM Results WHERE simulation_id = {sel}")
        if row.empty:
            st.info("No results for this simulation.")
        else:
            st.write("Result row")
            st.dataframe(row)
            # parse measurement JSON
            try:
                m = json.loads(row["measurement_data"].iloc[0])
                dfm = pd.DataFrame(list(m.items()), columns=["state", "counts"])
                st.bar_chart(dfm.set_index("state"))
            except Exception:
                st.info("Could not parse measurement_data JSON.")

with st.expander("Analytics", expanded=False):
    st.subheader("Analytics and reports")

    if st.button("Most active users (activity score)"):
        q = """
        SELECT 
            u.username,
            COUNT(DISTINCT q.id) AS total_qubits,
            COUNT(DISTINCT qc.id) AS total_circuits,
            (SELECT COUNT(*) FROM Simulations s2 JOIN Quantum_Circuits qc2 ON s2.circuit_id = qc2.id WHERE qc2.user_id = u.id) AS total_simulations,
            (COUNT(DISTINCT q.id) + COUNT(DISTINCT qc.id) + (SELECT COUNT(*) FROM Simulations s2 JOIN Quantum_Circuits qc2 ON s2.circuit_id = qc2.id WHERE qc2.user_id = u.id)) AS activity_score
        FROM Users u
        LEFT JOIN Qubits q ON q.user_id = u.id
        LEFT JOIN Quantum_Circuits qc ON qc.user_id = u.id
        GROUP BY u.id
        ORDER BY activity_score DESC;
        """
        df = run_select(q)
        st.dataframe(df)

    if st.button("Backend performance (avg accuracy)"):
        q = """
        SELECT s.backend, AVG(r.accuracy) AS avg_accuracy, COUNT(r.id) AS total_runs
        FROM Simulations s
        JOIN Results r ON r.simulation_id = s.id
        GROUP BY s.backend
        ORDER BY avg_accuracy DESC;
        """
        df = run_select(q)
        st.dataframe(df)

    if st.button("Circuit complexity (gate counts)"):
        q = """
        SELECT c.id AS circuit_id, c.name, COUNT(cg.gate_id) AS gate_count
        FROM Quantum_Circuits c
        LEFT JOIN Circuit_Gates cg ON cg.circuit_id = c.id
        GROUP BY c.id
        ORDER BY gate_count DESC;
        """
        df = run_select(q)
        st.dataframe(df)

    if st.button("Gate usage frequency"):
        q = """
        SELECT g.gate_type, COUNT(cg.gate_id) AS usage_count
        FROM Quantum_Gates g
        LEFT JOIN Circuit_Gates cg ON cg.gate_id = g.id
        GROUP BY g.id
        ORDER BY usage_count DESC;
        """
        df = run_select(q)
        st.dataframe(df)

    if st.button("Users with no simulations"):
        q = """
        SELECT u.username FROM Users u
        LEFT JOIN Quantum_Circuits qc ON qc.user_id = u.id
        LEFT JOIN Simulations s ON s.circuit_id = qc.id
        WHERE s.id IS NULL
        GROUP BY u.id;
        """
        df = run_select(q)
        st.dataframe(df)

    if st.button("Error rate vs accuracy (scatter)"):
        # pull data into pandas and plot (we parse JSON in python)
        q = """
        SELECT q.error_rate, r.accuracy, r.measurement_data
        FROM Qubits q
        JOIN Quantum_Circuits qc ON qc.user_id = q.user_id
        JOIN Simulations s ON s.circuit_id = qc.id
        JOIN Results r ON r.simulation_id = s.id
        WHERE r.accuracy IS NOT NULL;
        """
        df = run_select(q)
        if df.empty:
            st.info("No data available.")
        else:
            # parse measurement data optionally, but we only need error_rate vs accuracy
            import matplotlib.pyplot as plt
            fig, ax = plt.subplots()
            ax.scatter(df["error_rate"], df["accuracy"])
            ax.set_xlabel("Qubit error rate")
            ax.set_ylabel("Simulation accuracy")
            st.pyplot(fig)

with st.expander("Report generator", expanded=False):
    st.subheader("One-click report (HTML)")
    if st.button("Generate HTML report"):
        # Build a simple HTML with key tables
        users = run_select("SELECT * FROM Users")
        circuits = run_select("SELECT * FROM Quantum_Circuits")
        sims = run_select("SELECT s.*, r.accuracy FROM Simulations s LEFT JOIN Results r ON r.simulation_id = s.id")
        html = "<html><head><title>Quantum DB Report</title></head><body>"
        html += "<h1>Quantum DB Report</h1>"
        html += "<h2>Users</h2>"
        html += users.to_html(index=False)
        html += "<h2>Circuits</h2>"
        html += circuits.to_html(index=False)
        html += "<h2>Simulations</h2>"
        html += sims.to_html(index=False)
        html += "</body></html>"
        with open("quantum_report.html", "w") as f:
            f.write(html)
        st.success("quantum_report.html generated in project folder.")
        st.markdown("[Download report](quantum_report.html)")

st.markdown("---")
st.write("End of workflow page.")
