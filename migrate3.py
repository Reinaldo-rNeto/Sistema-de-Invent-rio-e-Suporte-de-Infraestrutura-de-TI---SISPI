import sqlite3

try:
    conn = sqlite3.connect('inventario.db')
    cursor = conn.cursor()
    # Tabela de Auditoria Mestra
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS auditoria_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER,
            nome_usuario TEXT,
            acao TEXT NOT NULL,
            detalhes TEXT NOT NULL,
            data_hora DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("Sucesso Migration Auditoria!")
except Exception as e:
    print(f"Erro: {e}")
