import sqlite3

def populate_equipamentos():
    conn = sqlite3.connect('c:/Users/kingo/Documents/Projeto_Facul/inventario.db')
    cursor = conn.cursor()

    # Buscando tipos e setores pra garantir que existem
    notebook = cursor.execute("SELECT id FROM tipos_equipamento WHERE nome LIKE '%Notebook%'").fetchone()
    desktop = cursor.execute("SELECT id FROM tipos_equipamento WHERE nome LIKE '%Desktop%'").fetchone()
    impressora = cursor.execute("SELECT id FROM tipos_equipamento WHERE nome LIKE '%Impressora%'").fetchone()
    
    rh = cursor.execute("SELECT id FROM setores WHERE nome LIKE '%Recursos Humanos%'").fetchone()
    cpd = cursor.execute("SELECT id FROM setores WHERE nome LIKE '%CPD%'").fetchone()
    comercial = cursor.execute("SELECT id FROM setores WHERE nome LIKE '%Comercial%'").fetchone()

    # IDs recuperados pros inserts, ou 1 como fallback pra evitar crache
    id_nb = notebook[0] if notebook else 1
    id_dk = desktop[0] if desktop else 2
    id_im = impressora[0] if impressora else 3
    id_rh = rh[0] if rh else 1
    id_cpd = cpd[0] if cpd else 4
    id_com = comercial[0] if comercial else 3

    equipamentos = [
        ('NB-001', id_nb, id_rh, 'Ativo', 'João Silva'),
        ('PC-102', id_dk, id_cpd, 'Ativo', 'Maria Souza'),
        ('IMP-050', id_im, id_com, 'Ativo', 'Uso Comum (Compartilhada)'),
        ('SW-024', 5, id_cpd, 'Manutenção', 'Infraestrutura')  # Exemplo em manutenção
    ]

    for eq in equipamentos:
        try:
            cursor.execute('INSERT INTO equipamentos (patrimonio, id_tipo, id_setor, status, responsavel) VALUES (?, ?, ?, ?, ?)', eq)
        except sqlite3.IntegrityError:
            pass # Ignora se já existir pelo patrimônio (UNIQUE)

    conn.commit()
    conn.close()
    print("Dados de equipamentos pré-lançados com sucesso!")

if __name__ == '__main__':
    populate_equipamentos()
