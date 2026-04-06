from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'chave_super_secreta_faculdade_inventario'

def get_db_connection():
    conn = sqlite3.connect('inventario.db')
    conn.row_factory = sqlite3.Row
    return conn

# ----------------------------------------------------
# Autenticação e Configuração
# ----------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        senha = request.form['senha']
        
        conn = get_db_connection()
        usuario = conn.execute('SELECT * FROM usuarios WHERE email = ? AND senha = ?', (email, senha)).fetchone()
        conn.close()
        
        if usuario:
            session['usuario_id'] = usuario['id']
            session['usuario_nome'] = usuario['nome']
            session['usuario_perfil'] = usuario['perfil']
            return redirect(url_for('dashboard'))
        else:
            flash('Credenciais inválidas. Tente novamente.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.before_request
def require_login():
    # Rotas permitidas sem login
    allowed_routes = ['login', 'static']
    if request.endpoint not in allowed_routes and 'usuario_id' not in session:
        return redirect(url_for('login'))

# ----------------------------------------------------
# 1. CRUD de Dashboard (Visão Geral)
# ----------------------------------------------------
@app.route('/')
@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    count_equipamentos = conn.execute('SELECT COUNT(*) FROM equipamentos').fetchone()[0]
    count_manutencoes = conn.execute('SELECT COUNT(*) FROM manutencoes').fetchone()[0]
    count_setores = conn.execute('SELECT COUNT(*) FROM setores').fetchone()[0]
    
    # 5 últimas manutenções
    ultimas_manutencoes = conn.execute('''
        SELECT m.data_intervencao, m.descricao, e.patrimonio, u.nome as tecnico 
        FROM manutencoes m
        JOIN equipamentos e ON m.id_equipamento = e.id
        JOIN usuarios u ON m.id_usuario = u.id
        ORDER BY m.id DESC LIMIT 5
    ''').fetchall()
    
    conn.close()
    return render_template('dashboard.html', 
                           total_equipamentos=count_equipamentos,
                           total_manutencoes=count_manutencoes,
                           total_setores=count_setores,
                           ultimas_manutencoes=ultimas_manutencoes)

# ----------------------------------------------------
# 2. CRUD Usuários
# ----------------------------------------------------
@app.route('/usuarios')
def usuarios_list():
    conn = get_db_connection()
    usuarios = conn.execute('SELECT * FROM usuarios').fetchall()
    conn.close()
    return render_template('usuarios_list.html', usuarios=usuarios)

@app.route('/usuarios/novo', methods=['GET', 'POST'])
def usuarios_novo():
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        senha = request.form['senha']
        perfil = request.form['perfil']
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO usuarios (nome, email, senha, perfil) VALUES (?, ?, ?, ?)',
                         (nome, email, senha, perfil))
            conn.commit()
            flash('Usuário cadastrado com sucesso!', 'success')
        except sqlite3.IntegrityError:
            flash('Erro: Email já cadastrado.', 'danger')
        conn.close()
        return redirect(url_for('usuarios_list'))
        
    return render_template('usuarios_form.html')

@app.route('/usuarios/<int:id>/editar', methods=['GET', 'POST'])
def usuarios_editar(id):
    conn = get_db_connection()
    usuario = conn.execute('SELECT * FROM usuarios WHERE id = ?', (id,)).fetchone()
    
    if request.method == 'POST':
        nome = request.form['nome']
        email = request.form['email']
        perfil = request.form['perfil']
        senha = request.form['senha'] # Opcional na edição real, mas mantido pra simplicidade
        
        if senha:
            conn.execute('UPDATE usuarios SET nome=?, email=?, senha=?, perfil=? WHERE id=?', 
                         (nome, email, senha, perfil, id))
        else:
            conn.execute('UPDATE usuarios SET nome=?, email=?, perfil=? WHERE id=?', 
                         (nome, email, perfil, id))
        conn.commit()
        conn.close()
        flash('Usuário atualizado com sucesso!', 'success')
        return redirect(url_for('usuarios_list'))
        
    return render_template('usuarios_form.html', usuario=usuario)

@app.route('/usuarios/<int:id>/delete', methods=['POST'])
def usuarios_delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM usuarios WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Usuário removido!', 'success')
    return redirect(url_for('usuarios_list'))

# ----------------------------------------------------
# 3. CRUD Setores
# ----------------------------------------------------
@app.route('/setores')
def setores_list():
    conn = get_db_connection()
    setores = conn.execute('SELECT * FROM setores').fetchall()
    conn.close()
    return render_template('setores_list.html', setores=setores)

@app.route('/setores/novo', methods=['GET', 'POST'])
def setores_novo():
    if request.method == 'POST':
        nome = request.form['nome']
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO setores (nome) VALUES (?)', (nome,))
            conn.commit()
            flash('Setor cadastrado com sucesso!', 'success')
        except:
            flash('Erro ao cadastrar setor (nome já existe).', 'danger')
        conn.close()
        return redirect(url_for('setores_list'))
        
    return render_template('setores_form.html')

@app.route('/setores/<int:id>/delete', methods=['POST'])
def setores_delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM setores WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Setor removido!', 'success')
    return redirect(url_for('setores_list'))


# ----------------------------------------------------
# 4. CRUD Tipos de Equipamento
# ----------------------------------------------------
@app.route('/tipos')
def tipos_list():
    conn = get_db_connection()
    tipos = conn.execute('SELECT * FROM tipos_equipamento').fetchall()
    conn.close()
    return render_template('tipos_list.html', tipos=tipos)

@app.route('/tipos/novo', methods=['GET', 'POST'])
def tipos_novo():
    if request.method == 'POST':
        nome = request.form['nome']
        descricao = request.form['descricao']
        
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO tipos_equipamento (nome, descricao) VALUES (?, ?)', (nome, descricao))
            conn.commit()
            flash('Tipo cadastrado com sucesso!', 'success')
        except:
            flash('Erro ao cadastrar.', 'danger')
        conn.close()
        return redirect(url_for('tipos_list'))
        
    return render_template('tipos_form.html')

@app.route('/tipos/<int:id>/delete', methods=['POST'])
def tipos_delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM tipos_equipamento WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Tipo removido!', 'success')
    return redirect(url_for('tipos_list'))

# ----------------------------------------------------
# 5. CRUD Equipamentos
# ----------------------------------------------------
@app.route('/equipamentos')
def equipamentos_list():
    conn = get_db_connection()
    equipamentos = conn.execute('''
        SELECT e.*, t.nome as tipo_nome, s.nome as setor_nome 
        FROM equipamentos e
        LEFT JOIN tipos_equipamento t ON e.id_tipo = t.id
        LEFT JOIN setores s ON e.id_setor = s.id
    ''').fetchall()
    conn.close()
    return render_template('equipamentos_list.html', equipamentos=equipamentos)

@app.route('/equipamentos/novo', methods=['GET', 'POST'])
def equipamentos_novo():
    conn = get_db_connection()
    if request.method == 'POST':
        patrimonio = request.form['patrimonio']
        id_tipo = request.form['id_tipo']
        id_setor = request.form['id_setor']
        status = request.form['status']
        responsavel = request.form['responsavel']
        
        try:
            conn.execute('INSERT INTO equipamentos (patrimonio, id_tipo, id_setor, status, responsavel) VALUES (?, ?, ?, ?, ?)',
                         (patrimonio, id_tipo, id_setor, status, responsavel))
            conn.commit()
            flash('Equipamento cadastrado com sucesso!', 'success')
            return redirect(url_for('equipamentos_list'))
        except sqlite3.IntegrityError:
            flash('Erro: Patrimônio já existe.', 'danger')
            
    # Listas para o dropdown
    tipos = conn.execute('SELECT * FROM tipos_equipamento').fetchall()
    setores = conn.execute('SELECT * FROM setores').fetchall()
    conn.close()
    return render_template('equipamentos_form.html', tipos=tipos, setores=setores)

@app.route('/equipamentos/<int:id>/editar', methods=['GET', 'POST'])
def equipamentos_editar(id):
    conn = get_db_connection()
    
    if request.method == 'POST':
        patrimonio = request.form['patrimonio']
        id_tipo = request.form['id_tipo']
        id_setor = request.form['id_setor']
        status = request.form['status']
        responsavel = request.form['responsavel']
        
        conn.execute('UPDATE equipamentos SET patrimonio=?, id_tipo=?, id_setor=?, status=?, responsavel=? WHERE id=?',
                     (patrimonio, id_tipo, id_setor, status, responsavel, id))
        conn.commit()
        flash('Equipamento atualizado com sucesso!', 'success')
        return redirect(url_for('equipamentos_list'))
        
    equipamento = conn.execute('SELECT * FROM equipamentos WHERE id=?', (id,)).fetchone()
    tipos = conn.execute('SELECT * FROM tipos_equipamento').fetchall()
    setores = conn.execute('SELECT * FROM setores').fetchall()
    conn.close()
    return render_template('equipamentos_form.html', equipamento=equipamento, tipos=tipos, setores=setores)

@app.route('/equipamentos/<int:id>/delete', methods=['POST'])
def equipamentos_delete(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM equipamentos WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Equipamento baixado (excluído) do sistema!', 'success')
    return redirect(url_for('equipamentos_list'))


# ----------------------------------------------------
# 6. CRUD Histórico de Manutenções
# ----------------------------------------------------
@app.route('/manutencoes')
def manutencoes_list():
    conn = get_db_connection()
    manutencoes = conn.execute('''
        SELECT m.*, e.patrimonio, u.nome as tecnico 
        FROM manutencoes m
        LEFT JOIN equipamentos e ON m.id_equipamento = e.id
        LEFT JOIN usuarios u ON m.id_usuario = u.id
        ORDER BY m.id DESC
    ''').fetchall()
    conn.close()
    return render_template('manutencoes_list.html', manutencoes=manutencoes)

@app.route('/manutencoes/novo', methods=['GET', 'POST'])
def manutencoes_novo():
    conn = get_db_connection()
    if request.method == 'POST':
        id_equipamento = request.form['id_equipamento']
        descricao = request.form['descricao']
        id_usuario = session.get('usuario_id')
        novo_status = request.form.get('novo_status')
        
        conn.execute('INSERT INTO manutencoes (id_equipamento, id_usuario, descricao) VALUES (?, ?, ?)',
                     (id_equipamento, id_usuario, descricao))
        
        if novo_status:
            conn.execute('UPDATE equipamentos SET status = ? WHERE id = ?', (novo_status, id_equipamento))
            
        conn.commit()
        flash('Registro de manutenção incluído!', 'success')
        conn.close()
        return redirect(url_for('manutencoes_list'))
        
    equipamentos = conn.execute('SELECT * FROM equipamentos').fetchall()
    conn.close()
    return render_template('manutencoes_form.html', equipamentos=equipamentos)


if __name__ == '__main__':
    import socket
    try:
        # Tenta se conectar a um IP externo pra descobrir qual placa de rede tem internet local
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        meu_ip = s.getsockname()[0]
        s.close()
    except Exception:
        meu_ip = "127.0.0.1"

    print("\n" + "="*70)
    print("🚀 SISTEMA DE INVENTÁRIO TI INICIADO E ONLINE!")
    print(f"💻 Acesso local (para você apresentar):   http://127.0.0.1:5000")
    print(f"📱 Acesso remoto (Link para os colegas):  http://{meu_ip}:5000")
    print("="*70 + "\n")
    
    app.run(host='0.0.0.0', debug=True)
