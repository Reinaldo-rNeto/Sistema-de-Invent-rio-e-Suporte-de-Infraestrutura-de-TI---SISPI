import sqlite3

try:
    conn = sqlite3.connect('inventario.db')
    conn.execute("ALTER TABLE notificacoes ADD COLUMN link TEXT DEFAULT '#'")
    conn.commit()
    conn.close()
    print("Coluna LINK adicionada com sucesso.")
except Exception as e:
    print(f"Erro: {e}")
