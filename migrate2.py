import sqlite3

try:
    conn = sqlite3.connect('inventario.db')
    cursor = conn.cursor()
    # Adicionando Propriedade de Ticket em Manutenções
    try:
        cursor.execute("ALTER TABLE manutencoes ADD COLUMN id_tecnico_aprovador INTEGER")
        cursor.execute("ALTER TABLE manutencoes ADD COLUMN data_aprovacao DATETIME")
        cursor.execute("ALTER TABLE manutencoes ADD COLUMN data_conclusao DATETIME")
    except Exception as e:
        print(f"Colunas ja existem ou erro: {e}")
        
    # Criando Tabela de Notificações
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notificacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_usuario INTEGER NOT NULL,
            mensagem TEXT NOT NULL,
            lida INTEGER DEFAULT 0,
            data_criacao DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_usuario) REFERENCES usuarios (id)
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Sucesso Migration Parte 4!")
except Exception as e:
    print(f"Erro geral: {e}")
