import sqlite3

def populate():
    conn = sqlite3.connect('c:/Users/kingo/Documents/Projeto_Facul/inventario.db')
    cursor = conn.cursor()

    # Inserindo Tipos de Equipamento para o Dropdown
    tipos = [
        ('Notebook Corporativo', 'Notebook padrão para funcionários'),
        ('Desktop Workstation', 'Desktop de alto desempenho'),
        ('Impressora LaserP&B', 'Impressora de uso compartilhado'),
        ('Roteador Wi-Fi', 'Ponto de acesso de rede sem fio'),
        ('Switch 24 Portas', 'Equipamento de distribuição de rede')
    ]
    for tipo in tipos:
        try:
            cursor.execute('INSERT INTO tipos_equipamento (nome, descricao) VALUES (?, ?)', tipo)
        except sqlite3.IntegrityError:
            pass # Ignora se já existir

    # Inserindo Setores para o Dropdown
    setores = [
        ('Recursos Humanos',),
        ('Financeiro',),
        ('Comercial',),
        ('CPD / T.I.',),
        ('Diretoria',)
    ]
    for setor in setores:
        try:
            cursor.execute('INSERT INTO setores (nome) VALUES (?)', setor)
        except sqlite3.IntegrityError:
            pass

    conn.commit()
    conn.close()
    print("Dados de demonstração (Setores e Tipos) inseridos com sucesso!")

if __name__ == '__main__':
    populate()
