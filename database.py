import sqlite3

def init_db():
    conn = sqlite3.connect('inventario.db')
    cursor = conn.cursor()

    # 1. Tabela Usuários (Equipe Técnica)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            perfil TEXT NOT NULL DEFAULT 'técnico'
        )
    ''')

    # 2. Tabela Setores
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS setores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL
        )
    ''')

    # 3. Tabela Tipos de Equipamento
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tipos_equipamento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL,
            descricao TEXT
        )
    ''')

    # 4. Tabela Equipamentos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS equipamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patrimonio TEXT UNIQUE NOT NULL,
            id_tipo INTEGER,
            id_setor INTEGER,
            status TEXT NOT NULL DEFAULT 'Ativo',
            responsavel TEXT,
            FOREIGN KEY (id_tipo) REFERENCES tipos_equipamento (id),
            FOREIGN KEY (id_setor) REFERENCES setores (id)
        )
    ''')

    # 5. Tabela de Manutenções (Histórico)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS manutencoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_equipamento INTEGER,
            id_usuario INTEGER,
            data_intervencao DATETIME DEFAULT CURRENT_TIMESTAMP,
            descricao TEXT NOT NULL,
            FOREIGN KEY (id_equipamento) REFERENCES equipamentos (id),
            FOREIGN KEY (id_usuario) REFERENCES usuarios (id)
        )
    ''')
    
    # Criar um usuário admin inicial (senha padrão 'admin123' em texto puro por enquanto, 
    # para ser fácil de testar o MVP. Numa aplicação real usariamos hash).
    cursor.execute("SELECT * FROM usuarios WHERE email = 'admin@admin.com'")
    if not cursor.fetchone():
        cursor.execute("INSERT INTO usuarios (nome, email, senha, perfil) VALUES (?, ?, ?, ?)", 
                       ('Administrador', 'admin@admin.com', 'admin123', 'admin'))

    conn.commit()
    conn.close()
    print("Banco de dados 'inventario.db' inicializado com sucesso, as 5 tabelas foram criadas.")

if __name__ == '__main__':
    init_db()
