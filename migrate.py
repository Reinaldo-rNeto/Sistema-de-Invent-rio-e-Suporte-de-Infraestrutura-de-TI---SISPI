import sqlite3

try:
    conn = sqlite3.connect('inventario.db')
    cursor = conn.cursor()
    cursor.execute("ALTER TABLE manutencoes ADD COLUMN status_ticket TEXT DEFAULT 'Pendente'")
    cursor.execute("UPDATE manutencoes SET status_ticket = 'Concluído'")
    conn.commit()
    conn.close()
    print("Sucesso!")
except Exception as e:
    print(f"Erro ignorado ou ja existe: {e}")
