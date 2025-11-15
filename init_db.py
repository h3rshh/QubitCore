import sqlite3

def init():
    conn = sqlite3.connect("quantum.db")
    c = conn.cursor()

    # Users
    c.execute("""
    CREATE TABLE IF NOT EXISTS Users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        role TEXT CHECK(role IN ('Researcher','Student','Admin')) DEFAULT 'Student',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        email TEXT
    );
    """)

    # Qubits
    c.execute("""
    CREATE TABLE IF NOT EXISTS Qubits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        state TEXT NOT NULL,
        error_rate REAL CHECK (error_rate >= 0 AND error_rate <= 1),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_id INT,
        FOREIGN KEY(user_id) REFERENCES Users(id) ON DELETE CASCADE
    );
    """)

    # Quantum_Gates
    c.execute("""
    CREATE TABLE IF NOT EXISTS Quantum_Gates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        gate_type TEXT UNIQUE NOT NULL,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Quantum_Circuits
    c.execute("""
    CREATE TABLE IF NOT EXISTS Quantum_Circuits (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        user_id INT,
        FOREIGN KEY(user_id) REFERENCES Users(id) ON DELETE CASCADE
    );
    """)

    # Circuit_Gates (junction)
    c.execute("""
    CREATE TABLE IF NOT EXISTS Circuit_Gates (
        circuit_id INT,
        gate_id INT,
        position INT DEFAULT 0,
        PRIMARY KEY (circuit_id, gate_id, position),
        FOREIGN KEY(circuit_id) REFERENCES Quantum_Circuits(id) ON DELETE CASCADE,
        FOREIGN KEY(gate_id) REFERENCES Quantum_Gates(id) ON DELETE CASCADE
    );
    """)

    # Simulations
    c.execute("""
    CREATE TABLE IF NOT EXISTS Simulations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        circuit_id INT,
        backend TEXT NOT NULL,
        shots INT CHECK (shots > 0),
        status TEXT CHECK(status IN ('Pending','Running','Completed','Failed')) DEFAULT 'Pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(circuit_id) REFERENCES Quantum_Circuits(id) ON DELETE CASCADE
    );
    """)

    # Results
    c.execute("""
    CREATE TABLE IF NOT EXISTS Results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        simulation_id INT UNIQUE,
        measurement_data TEXT,
        accuracy REAL CHECK(accuracy >= 0 AND accuracy <= 100),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(simulation_id) REFERENCES Simulations(id) ON DELETE CASCADE
    );
    """)

    # Seed data (use INSERT OR IGNORE so re-running is safe)
    c.execute("INSERT OR IGNORE INTO Users (id, username, role) VALUES (1, 'Rohan', 'Researcher')")
    c.execute("INSERT OR IGNORE INTO Users (id, username, role) VALUES (2, 'Saiesh', 'Student')")
    c.execute("INSERT OR IGNORE INTO Users (id, username, role) VALUES (3, 'Harsh', 'Admin')")

    c.execute("INSERT OR IGNORE INTO Qubits (id, state, error_rate, user_id) VALUES (1, '0', 0.010, 1)")
    c.execute("INSERT OR IGNORE INTO Qubits (id, state, error_rate, user_id) VALUES (2, '1', 0.050, 1)")
    c.execute("INSERT OR IGNORE INTO Qubits (id, state, error_rate, user_id) VALUES (3, '|+>', 0.020, 2)")

    c.execute("INSERT OR IGNORE INTO Quantum_Gates (id, gate_type, description) VALUES (1, 'Hadamard', 'Creates superposition')")
    c.execute("INSERT OR IGNORE INTO Quantum_Gates (id, gate_type, description) VALUES (2, 'Pauli-X', 'Bit-flip gate')")
    c.execute("INSERT OR IGNORE INTO Quantum_Gates (id, gate_type, description) VALUES (3, 'CNOT', 'Controlled NOT gate')")

    c.execute("INSERT OR IGNORE INTO Quantum_Circuits (id, name, description, user_id) VALUES (1, 'Bell State Circuit', 'Generates entanglement', 1)")
    c.execute("INSERT OR IGNORE INTO Quantum_Circuits (id, name, description, user_id) VALUES (2, 'Simple Flip Circuit', 'Applies Pauli-X', 2)")

    # Circuit_Gates with position (order)
    c.execute("INSERT OR IGNORE INTO Circuit_Gates (circuit_id, gate_id, position) VALUES (1, 1, 1)")
    c.execute("INSERT OR IGNORE INTO Circuit_Gates (circuit_id, gate_id, position) VALUES (1, 3, 2)")
    c.execute("INSERT OR IGNORE INTO Circuit_Gates (circuit_id, gate_id, position) VALUES (2, 2, 1)")

    c.execute("INSERT OR IGNORE INTO Simulations (id, circuit_id, backend, shots, status) VALUES (1, 1, 'Qiskit_Aer', 1024, 'Completed')")
    c.execute("INSERT OR IGNORE INTO Simulations (id, circuit_id, backend, shots, status) VALUES (2, 2, 'Qiskit_Aer', 512, 'Running')")

    c.execute("INSERT OR IGNORE INTO Results (id, simulation_id, measurement_data, accuracy) VALUES (1, 1, '{\"00\":512, \"11\":512}', 98.75)")

    conn.commit()
    conn.close()
    print("quantum.db initialized and seeded.")

if __name__ == "__main__":
    init()
