import sqlite3

try:
    conn = sqlite3.connect('inventario.db')
    conn.execute("ALTER TABLE usuarios ADD COLUMN genero TEXT DEFAULT 'M'")
    conn.commit()
    conn.close()
    print("Coluna genero adicionada com sucesso.")
except Exception as e:
    print(f"Erro: {e}")
