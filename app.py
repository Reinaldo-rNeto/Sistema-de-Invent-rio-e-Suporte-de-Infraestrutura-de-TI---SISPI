from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'chave_super_secreta_faculdade_inventario'

def get_db_connection():
    conn = sqlite3.connect('inventario.db')
    conn.row_factory = sqlite3.Row
    return conn

def registrar_log(conn, acao, detalhes):
    id_usuario = session.get('usuario_id', 0)
    nome = session.get('usuario_nome', 'Desconhecido')
    try:
        conn.execute('INSERT INTO auditoria_logs (id_usuario, nome_usuario, acao, detalhes) VALUES (?, ?, ?, ?)',
                     (id_usuario, nome, acao, detalhes))
    except Exception as e:
        print("Erro log:", e)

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
            session['usuario_genero'] = usuario['genero'] if 'genero' in usuario.keys() and usuario['genero'] else 'M'
            return redirect(url_for('dashboard'))
        else:
            flash('Credenciais inválidas. Tente novamente.', 'danger')
            
    return render_template('login.html')

@app.route('/esqueci_senha', methods=['GET', 'POST'])
def esqueci_senha():
    if request.method == 'POST':
        email_sos = request.form.get('email')
        conn = get_db_connection()
        user = conn.execute('SELECT id, nome FROM usuarios WHERE email = ?', (email_sos,)).fetchone()
        
        if user:
            # Emitir SOS para os admins
            admins = conn.execute("SELECT id FROM usuarios WHERE perfil = 'admin'").fetchall()
            for a in admins:
                conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', 
                             (a['id'], f"🆘 SOS SENHA: O usuário {user['nome']} ({email_sos}) perdeu o acesso e precisa de reset imediato!", url_for('usuarios_list')))
            conn.commit()
            flash('Alerta vermelho enviado! A Diretoria entrará em contato com a sua senha provisória.', 'success')
        else:
            flash('E-mail não encontrado na base de dados.', 'danger')
            
        conn.close()
        return redirect(url_for('esqueci_senha'))
    return render_template('esqueci_senha.html')

@app.route('/meu_perfil', methods=['GET', 'POST'])
def meu_perfil():
    if 'usuario_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    id_usuario = session['usuario_id']
    
    if request.method == 'POST':
        nome = request.form['nome']
        genero = request.form['genero']
        nova_senha = request.form.get('nova_senha')
        
        if nova_senha and nova_senha.strip() != "":
            conn.execute('UPDATE usuarios SET nome = ?, genero = ?, senha = ? WHERE id = ?', 
                         (nome, genero, nova_senha, id_usuario))
            flash('Perfil e senha atualizados com sucesso!', 'success')
        else:
            conn.execute('UPDATE usuarios SET nome = ?, genero = ? WHERE id = ?', 
                         (nome, genero, id_usuario))
            flash('Perfil atualizado com sucesso!', 'success')
            
        session['usuario_nome'] = nome
        session['usuario_genero'] = genero
        
        conn.commit()
    
    u = conn.execute('SELECT * FROM usuarios WHERE id = ?', (id_usuario,)).fetchone()
    conn.close()
    
    return render_template('meu_perfil.html', u=u)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.before_request
def require_login():
    # Rotas permitidas sem login
    allowed_routes = ['login', 'static', 'esqueci_senha']
    if request.endpoint not in allowed_routes and 'usuario_id' not in session:
        return redirect(url_for('login'))

    # Controle de Acesso Baseado em Perfis Hierarchy (RBAC)
    if 'usuario_id' in session and request.endpoint and request.endpoint not in allowed_routes + ['logout', 'dashboard']:
        perfil = session.get('usuario_perfil')
        endpoint = request.endpoint
        
        # 1. ACESSOS DE NÍVEL (RH / Tabela de Usuários)
        if endpoint.startswith('usuarios_') and perfil not in ['admin', 'técnico']:
            flash('Acesso Negado: Você não participa da Gestão de Acessos.', 'danger')
            return redirect(url_for('dashboard'))
            
        # 2. RESTRIÇÕES DO USUÁRIO COMUM (Operador Base)
        if perfil == 'usuario':
            # Proibir de ver ou cadastrar configurações internas
            if endpoint.startswith('setores_') or endpoint.startswith('tipos_'):
                flash('Acesso Negado: Área restrita à equipe Técnica.', 'danger')
                return redirect(url_for('dashboard'))
            # Proibir adição, edição ou exclusão do Banco Central de Equipamentos
            if endpoint in ['equipamentos_novo', 'equipamentos_editar', 'equipamentos_delete']:
                flash('Permissão de Inventário Negada! Você não tem autoridade para alterar/apagar a base de Ativos. Abra um Chamado no Helpdesk para solucionar.', 'danger')
                return redirect(url_for('dashboard'))
            # Proibir qualquer tentativa de editar ou forçar exclusão de URL genérica
            if endpoint.endswith('_editar') or endpoint.endswith('_delete'):
                flash('Permissão Insuficiente! Operadores não podem Editar ou Apagar dados históricos.', 'danger')
                return redirect(url_for('dashboard'))

# ----------------------------------------------------
# 0. Contexto Global (Sininho de Notificações)
# ----------------------------------------------------
@app.context_processor
def injetar_notificacoes():
    if 'usuario_id' in session:
        conn = get_db_connection()
        user_id = session['usuario_id']
        notifs_novas = conn.execute('SELECT * FROM notificacoes WHERE id_usuario = ? AND lida = 0 ORDER BY id DESC', (user_id,)).fetchall()
        notifs_historico = conn.execute('SELECT * FROM notificacoes WHERE id_usuario = ? AND lida = 1 ORDER BY id DESC LIMIT 30', (user_id,)).fetchall()
        conn.close()
        return dict(notifs_novas=notifs_novas, notifs_historico=notifs_historico, total_notifs=len(notifs_novas))
    return dict(notifs_novas=[], notifs_historico=[], total_notifs=0)

@app.route('/notificacoes/ler_todas', methods=['POST'])
def ler_notificacoes():
    if 'usuario_id' in session:
        conn = get_db_connection()
        conn.execute('UPDATE notificacoes SET lida = 1 WHERE id_usuario = ?', (session['usuario_id'],))
        conn.commit()
        conn.close()
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/notificacoes/limpar', methods=['POST'])
def notificacoes_limpar():
    if 'usuario_id' in session:
        conn = get_db_connection()
        conn.execute('DELETE FROM notificacoes WHERE id_usuario = ?', (session['usuario_id'],))
        conn.commit()
        conn.close()
        flash('Histórico de notificações esvaziado com sucesso.', 'success')
    return redirect(request.referrer or url_for('dashboard'))

@app.route('/api/notificacoes_count')
def api_notificacoes_count():
    if 'usuario_id' not in session: return {"count": 0}
    conn = get_db_connection()
    count = conn.execute('SELECT COUNT(*) FROM notificacoes WHERE id_usuario = ? AND lida = 0', (session['usuario_id'],)).fetchone()[0]
    conn.close()
    return {"count": count}

@app.route('/api/notificacoes_html')
def api_notificacoes_html():
    if 'usuario_id' not in session: return ""
    conn = get_db_connection()
    user_id = session['usuario_id']
    notifs_novas = conn.execute('SELECT * FROM notificacoes WHERE id_usuario = ? AND lida = 0 ORDER BY id DESC', (user_id,)).fetchall()
    notifs_historico = conn.execute('SELECT * FROM notificacoes WHERE id_usuario = ? AND lida = 1 ORDER BY id DESC LIMIT 30', (user_id,)).fetchall()
    conn.close()
    return render_template('notificacoes_fragment.html', notifs_novas=notifs_novas, notifs_historico=notifs_historico)

# ----------------------------------------------------
# 1. CRUD de Dashboard e Auditoria
# ----------------------------------------------------
@app.route('/auditoria')
def auditoria_list():
    if session.get('usuario_perfil') != 'admin':
        flash('Acesso Negado: Tela reservada para o Diretor/Master.', 'danger')
        return redirect(url_for('dashboard'))
    conn = get_db_connection()
    logs = conn.execute('SELECT * FROM auditoria_logs ORDER BY id DESC LIMIT 200').fetchall()
    conn.close()
    return render_template('auditoria.html', logs=logs)

@app.route('/')
@app.route('/dashboard')
def dashboard():
    conn = get_db_connection()
    data_inicio = request.args.get('data_inicio', '')
    data_fim = request.args.get('data_fim', '')
    
    where_m = ""
    where_c = ""
    params = []
    
    if data_inicio and data_fim:
        where_m = "WHERE date(m.data_intervencao) >= ? AND date(m.data_intervencao) <= ?"
        where_c = "WHERE date(data_intervencao) >= ? AND date(data_intervencao) <= ?"
        params = [data_inicio, data_fim]
    elif data_inicio:
        where_m = "WHERE date(m.data_intervencao) >= ?"
        where_c = "WHERE date(data_intervencao) >= ?"
        params = [data_inicio]
    elif data_fim:
        where_m = "WHERE date(m.data_intervencao) <= ?"
        where_c = "WHERE date(data_intervencao) <= ?"
        params = [data_fim]

    count_equipamentos = conn.execute('SELECT COUNT(*) FROM equipamentos').fetchone()[0]
    count_manutencoes = conn.execute(f'SELECT COUNT(*) FROM manutencoes {where_c}', params).fetchone()[0]
    count_setores = conn.execute('SELECT COUNT(*) FROM setores').fetchone()[0]
    
    # 5 últimas manutenções (filtradas)
    query_ultimas = f'''
        SELECT m.data_intervencao, m.descricao, e.patrimonio, u.nome as tecnico, u.genero as tecnico_genero
        FROM manutencoes m
        JOIN equipamentos e ON m.id_equipamento = e.id
        JOIN usuarios u ON m.id_usuario = u.id
        {where_m}
        ORDER BY m.id DESC LIMIT 5
    '''
    ultimas_manutencoes = conn.execute(query_ultimas, params).fetchall()
    
    # Coletando métricas BI para Chart.js
    stats_eq = conn.execute("SELECT status, COUNT(*) as c FROM equipamentos GROUP BY status").fetchall()
    
    raw_stats_tk = conn.execute(f"SELECT status_ticket, COUNT(*) as c FROM manutencoes {where_c} GROUP BY status_ticket", params).fetchall()
    # Garantir que as categorias raízes sempre existam (Mesmo zeradas) para o gráfico não depletar barras
    dict_tk = {'Pendente': 0, 'Em Andamento': 0, 'Concluído': 0}
    for r in raw_stats_tk:
        dict_tk[r['status_ticket']] = r['c']
        
    stats_tk = [{'status_ticket': k, 'c': v} for k, v in dict_tk.items()]
    
    conn.close()
    import json
    return render_template('dashboard.html', 
                           total_equipamentos=count_equipamentos,
                           total_manutencoes=count_manutencoes,
                           total_setores=count_setores,
                           ultimas_manutencoes=ultimas_manutencoes,
                           chart_eq_labels=json.dumps([r['status'] for r in stats_eq]),
                           chart_eq_data=json.dumps([r['c'] for r in stats_eq]),
                           chart_tk_labels=json.dumps([r['status_ticket'] for r in stats_tk]),
                           chart_tk_data=json.dumps([r['c'] for r in stats_tk]))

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
        genero = request.form.get('genero', 'M')
        
        # Bloqueio RH: Tecnico operando RH
        if session.get('usuario_perfil') == 'técnico' and perfil != 'usuario':
            flash('Ação Ilegal Registrada. Você tem permissão apenas de criar contas "Usuário Comum".', 'danger')
            return redirect(url_for('usuarios_novo'))
            
        conn = get_db_connection()
        try:
            conn.execute('INSERT INTO usuarios (nome, email, senha, perfil, genero) VALUES (?, ?, ?, ?, ?)',
                         (nome, email, senha, perfil, genero))
            registrar_log(conn, "USUÁRIO CRIADO", f"Cadastrou conta: {nome} ({perfil})")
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
        genero = request.form.get('genero', 'M')
        senha = request.form['senha'] # Opcional na edição real, mas mantido pra simplicidade
        
        if senha:
            conn.execute('UPDATE usuarios SET nome=?, email=?, senha=?, perfil=?, genero=? WHERE id=?', 
                         (nome, email, senha, perfil, genero, id))
        else:
            conn.execute('UPDATE usuarios SET nome=?, email=?, perfil=?, genero=? WHERE id=?', 
                         (nome, email, perfil, genero, id))
        conn.commit()
        conn.close()
        flash('Usuário atualizado com sucesso!', 'success')
        return redirect(url_for('usuarios_list'))
        
    return render_template('usuarios_form.html', usuario=usuario)

@app.route('/usuarios/<int:id>/delete', methods=['POST'])
def usuarios_delete(id):
    conn = get_db_connection()
    user = conn.execute('SELECT nome, email FROM usuarios WHERE id = ?', (id,)).fetchone()
    if user:
        registrar_log(conn, "EXCLUSÃO DE USUÁRIO", f"Deletou {user['nome']} ({user['email']})")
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
    setor = conn.execute('SELECT nome FROM setores WHERE id = ?', (id,)).fetchone()
    if setor:
        registrar_log(conn, "EXCLUSÃO DE SETOR", f"Deletou setor: {setor['nome']}")
    conn.execute('DELETE FROM setores WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('setores_list'))

# ----------------------------------------------------
# 3.1. Rota de AutoServiço RH (Elevação de Acesso)
# ----------------------------------------------------
@app.route('/solicitar_promocao', methods=['GET', 'POST'])
def solicitar_promocao():
    if request.method == 'POST':
        alvo_rh = request.form['alvo_rh']
        motivo = request.form['motivo']
        id_usuario = session.get('usuario_id')
        
        descricao = f"📌 [Alvo RH: {alvo_rh}]\nJustificativa: {motivo}"
        
        conn = get_db_connection()
        # Inserindo ticket sem equipamento (ID = NULL no banco vai ficar None)
        conn.execute('INSERT INTO manutencoes (id_equipamento, id_usuario, descricao, status_ticket) VALUES (NULL, ?, ?, ?)',
                     (id_usuario, descricao, 'Pendente'))
        
        # Notificar Admin
        admins = conn.execute("SELECT id FROM usuarios WHERE perfil = 'admin'").fetchall()
        for a in admins:
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', 
                         (a['id'], f"🔐 Solicitação de Acesso: {session.get('usuario_nome')} quer virar {alvo_rh}.", url_for('solicitar_promocao')))
        
        conn.commit()
        conn.close()
        flash('Sua solicitação de elevação de conta foi enviada com sucesso à Diretoria.', 'success')
        return redirect(url_for('dashboard'))
    conn = get_db_connection()
    pedidos_pendentes = []
    todos_usuarios = []
    
    if session.get('usuario_perfil') == 'admin':
        pedidos_pendentes = conn.execute('''
            SELECT m.*, u.nome as tecnico 
            FROM manutencoes m
            JOIN usuarios u ON m.id_usuario = u.id
            WHERE m.descricao LIKE '%[Alvo RH:%' AND m.status_ticket = 'Pendente'
            ORDER BY m.id DESC
        ''').fetchall()
        
        todos_usuarios = conn.execute('SELECT * FROM usuarios ORDER BY nome ASC').fetchall()
        
    conn.close()
    return render_template('promocao_form.html', pedidos_pendentes=pedidos_pendentes, todos_usuarios=todos_usuarios)

@app.route('/forcar_cargo/<int:id>', methods=['POST'])
def forcar_cargo(id):
    if session.get('usuario_perfil') != 'admin':
        return redirect(url_for('dashboard'))
    
    novo_perfil = request.form.get('novo_perfil')
    conn = get_db_connection()
    
    conn.execute('UPDATE usuarios SET perfil = ? WHERE id = ?', (novo_perfil, id))
    
    msg = f"⚡ ADMIN: Seu perfil foi alterado forçadamente para {novo_perfil.upper()}!"
    conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', (id, msg, url_for('dashboard')))
    
    registrar_log(conn, "ALTERAÇÃO FORÇADA DE PERFIL", f"O admin alterou o cargo do user {id} para {novo_perfil}")
    conn.commit()
    conn.close()
    
    flash('Nível de acesso do usuário foi alterado instantaneamente!', 'success')
    return redirect(url_for('solicitar_promocao'))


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
        status_insercao = request.form['status']
        
        if session.get('usuario_perfil') == 'usuario':
            status_insercao = 'Pendente Aprovação'
            
        responsavel = request.form['responsavel']
        
        try:
            cursor = conn.cursor()
            cursor.execute('INSERT INTO equipamentos (patrimonio, id_tipo, id_setor, status, responsavel) VALUES (?, ?, ?, ?, ?)',
                         (patrimonio, id_tipo, id_setor, status_insercao, responsavel))
                         
            # Automação Fast-Track: Criação de Ticket via Novo Cadastro
            if status_insercao == 'Pendente Aprovação':
                id_nova_maq = cursor.lastrowid
                descricao_auto = f"📌 [Alvo: Ativo]\nSolicitação de liberação/cadastro na doca de uma nova máquina sob a etiqueta ({patrimonio})."
                conn.execute('INSERT INTO manutencoes (id_equipamento, id_usuario, descricao, status_ticket) VALUES (?, ?, ?, ?)',
                             (id_nova_maq, session['usuario_id'], descricao_auto, 'Pendente'))
                
                # Alerta Equipe TI
                tecnicos = conn.execute("SELECT id FROM usuarios WHERE perfil IN ('admin', 'técnico')").fetchall()
                for t in tecnicos:
                    conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', 
                                 (t['id'], f"📦 Quarentena: A máquina {patrimonio} está aguardando liberação na Fila.", url_for('manutencoes_list')))
                
                registrar_log(conn, "MÁQUINA EM QUARENTENA", f"Enviou a máq. {patrimonio} para aprovação técnica.")
                flash('Máquina registrada com status de Quarentena! Um chamado automático foi criado e enviado à TI.', 'success')
            else:
                registrar_log(conn, "NOVO EQUIPAMENTO", f"Adicionou maq ativa {patrimonio}")
                flash('Equipamento cadastrado com sucesso!', 'success')
                
            conn.commit()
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
    eq = conn.execute('SELECT patrimonio FROM equipamentos WHERE id = ?', (id,)).fetchone()
    if eq:
        registrar_log(conn, "EXCLUSÃO DE EQUIPAMENTO", f"Removeu: {eq['patrimonio']}")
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
        SELECT m.*, e.patrimonio, u.nome as tecnico, u.genero as tecnico_genero, ua.nome as tecnico_aprovador, ua.genero as aprovador_genero
        FROM manutencoes m
        LEFT JOIN equipamentos e ON m.id_equipamento = e.id
        LEFT JOIN usuarios u ON m.id_usuario = u.id
        LEFT JOIN usuarios ua ON m.id_tecnico_aprovador = ua.id
        ORDER BY m.id DESC
    ''').fetchall()
    conn.close()
    return render_template('manutencoes_list.html', manutencoes=manutencoes)

@app.route('/manutencoes/novo', methods=['GET', 'POST'])
def manutencoes_novo():
    conn = get_db_connection()
    if request.method == 'POST':
        id_equipamento = request.form.get('id_equipamento')
        if not id_equipamento or id_equipamento == "":
            id_equipamento = None
            
        descricao = request.form['descricao']
        status_sugerido = request.form.get('status_sugerido')
        id_usuario = session.get('usuario_id')
        
        # Concatena a sugestão do usuário no próprio texto do ticket
        if status_sugerido:
            descricao_final = f"📌 [Alvo: {status_sugerido}]\n{descricao}"
        else:
            descricao_final = descricao
        
        # Registra a solicitação como PENDENTE na tabela de manutenções
        conn.execute('INSERT INTO manutencoes (id_equipamento, id_usuario, descricao, status_ticket) VALUES (?, ?, ?, ?)',
                     (id_equipamento, id_usuario, descricao_final, 'Pendente'))
                     
        # Alerta para todos da equipe de TI
        tecnicos = conn.execute("SELECT id FROM usuarios WHERE perfil IN ('admin', 'técnico')").fetchall()
        for t in tecnicos:
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', 
                         (t['id'], f"⚠️ Novo Ticket Pendente! Aberto por {session.get('usuario_nome')}.", url_for('manutencoes_list')))
                         
        registrar_log(conn, "NOVO TICKET", f"Solicitou suporte para equip. ID {id_equipamento}")
        
        conn.commit()
        flash('Sua solicitação de manutenção foi enviada com sucesso e aguarda aprovação!', 'success')
        conn.close()
        return redirect(url_for('manutencoes_list'))
        
    equipamentos = conn.execute('SELECT * FROM equipamentos').fetchall()
    conn.close()
    return render_template('manutencoes_form.html', equipamentos=equipamentos)

# -- ROTAS DE WORKFLOW (Apenas Admin/Técnico) --
@app.route('/manutencoes/<int:id>/aprovar', methods=['POST'])
def manutencoes_aprovar(id):
    if session.get('usuario_perfil') == 'usuario':
        return redirect(url_for('manutencoes_list'))
    conn = get_db_connection()
    # Usando LEFT JOIN equipamentos porque o equipamento pode ser nulo se for ticket RH
    m = conn.execute('SELECT m.id_equipamento, m.id_usuario, m.descricao, e.patrimonio, e.status as current_status FROM manutencoes m LEFT JOIN equipamentos e ON m.id_equipamento = e.id WHERE m.id = ?', (id,)).fetchone()
    if m:
        hoje = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        id_tec = session['usuario_id']
        nome_tec = session['usuario_nome']
        
        alvo_rh_admin = "📌 [Alvo RH: admin]" in m['descricao']
        alvo_rh_tecnico = "📌 [Alvo RH: técnico]" in m['descricao']
        
        alvo_inativo = "📌 [Alvo: Inativo]" in m['descricao']
        alvo_ativo = "📌 [Alvo: Ativo]" in m['descricao']
        
        # Cenário Supremo: Promoção de Cargo Humano (RH)
        if alvo_rh_admin or alvo_rh_tecnico:
            if session.get('usuario_perfil') != 'admin':
                flash('ERRO DE SEGURANÇA: Apenas a Diretoria (Admin Pleno) tem autoridade de aprovar Escalada de Acesso de usuário.', 'danger')
                registrar_log(conn, "TENTATIVA ILEGAL DE PROMOÇÃO", f"O técnico {nome_tec} tentou aprovar ingresso em cargo de gerência.")
                conn.close()
                return redirect(url_for('manutencoes_list'))
                
            novo_perfil = 'admin' if alvo_rh_admin else 'técnico'
            
            conn.execute('UPDATE usuarios SET perfil = ? WHERE id = ?', (novo_perfil, m['id_usuario']))
            conn.execute('UPDATE manutencoes SET status_ticket = ?, id_tecnico_aprovador = ?, data_aprovacao = ?, data_conclusao = ? WHERE id = ?', ('Concluído', id_tec, hoje, hoje, id))
            
            msg = f"🎉 PARABÉNS! Você foi promovido Oficialmente!! Sua conta agora é nível: {novo_perfil.upper()}. Relogue para enxergar tudo."
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', (m['id_usuario'], msg, url_for('dashboard')))
            registrar_log(conn, "PROMOÇÃO FAST-TRACK DE RH", f"Deu cargo de {novo_perfil} para usuário ID: {m['id_usuario']}")
            flash(f'Automação Lida [RH]: O usuário foi promovido a {novo_perfil} com sucesso absoluto.', 'success')
            conn.commit()
            conn.close()
            return redirect(url_for('manutencoes_list'))
            
        # Cenário 2: Conversão Instantânea de Baixa
        elif alvo_inativo:
            conn.execute('UPDATE manutencoes SET status_ticket = ?, id_tecnico_aprovador = ?, data_aprovacao = ?, data_conclusao = ? WHERE id = ?', ('Concluído', id_tec, hoje, hoje, id))
            conn.execute('UPDATE equipamentos SET status = ? WHERE id = ?', ('Inativo', m['id_equipamento']))
            
            msg = f"📉 RESOLUÇÃO AUTOMÁTICA! O computador {m['patrimonio']} foi INATIVADO como sucata por {nome_tec}."
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', (m['id_usuario'], msg, url_for('manutencoes_list')))
            registrar_log(conn, "BAIXA AUTOMÁTICA FAST-TRACK", f"Inativou maq. {m['patrimonio']}")
            flash('Regra Lida [INATIVO]: Equipamento tomou baixa do sistema e ticket concluído!', 'success')

        # Cenário 3: Liberação de Quarentena de Nova Máquina
        elif alvo_ativo and m['current_status'] == 'Pendente Aprovação':
            conn.execute('UPDATE manutencoes SET status_ticket = ?, id_tecnico_aprovador = ?, data_aprovacao = ?, data_conclusao = ? WHERE id = ?', ('Concluído', id_tec, hoje, hoje, id))
            conn.execute('UPDATE equipamentos SET status = ? WHERE id = ?', ('Ativo', m['id_equipamento']))
            
            msg = f"✅ APROVAÇÃO TÉCNICA: A nova máquina {m['patrimonio']} que você cadastrou foi aceita e ativada!"
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', (m['id_usuario'], msg, url_for('equipamentos_list')))
            registrar_log(conn, "LIBERAÇÃO DE NOVO CADASTRO", f"Ativou {m['patrimonio']}")
            flash('Regra Lida [CADASTRO-ATIVO]: Máquina desceu da quarentena para ATIVO imediatamente.', 'success')

        # Cenário 1: Fluxo Base (Mandou consertar, leva dias)
        else:
            conn.execute('UPDATE manutencoes SET status_ticket = ?, id_tecnico_aprovador = ?, data_aprovacao = ? WHERE id = ?', ('Em Andamento', id_tec, hoje, id))
            conn.execute('UPDATE equipamentos SET status = ? WHERE id = ?', ('Em Manutenção', m['id_equipamento']))
            
            msg = f"🔧 A sua recíproca para a máquina {m['patrimonio']} foi aceita pelo técnico {nome_tec}! Reparo no galpão iniciado."
            conn.execute('INSERT INTO notificacoes (id_usuario, mensagem, link) VALUES (?, ?, ?)', (m['id_usuario'], msg, url_for('manutencoes_list')))
            registrar_log(conn, "TICKET ASSUMIDO LENTO", f"Travou conserto em andamento: {m['patrimonio']}")
            flash('Ticket Assumido Padrão! O Equipamento ficará aguardando o Fim do conserto real.', 'success')
        
        conn.commit()
    conn.close()
    return redirect(url_for('manutencoes_list'))

@app.route('/manutencoes/<int:id>/concluir', methods=['POST'])
def manutencoes_concluir(id):
    if session.get('usuario_perfil') == 'usuario':
        return redirect(url_for('manutencoes_list'))
    conn = get_db_connection()
    m = conn.execute('SELECT m.id_equipamento, m.id_usuario, m.id_tecnico_aprovador, e.patrimonio FROM manutencoes m JOIN equipamentos e ON m.id_equipamento = e.id WHERE m.id = ?', (id,)).fetchone()
    
    if m:
        # Trava de Segurança Pessoal: Ninguém exceto o Próprio Tecnico (ou Master Admin) pode fechar
        if session['usuario_id'] != m['id_tecnico_aprovador'] and session['usuario_perfil'] != 'admin':
            flash('Você não tem permissão para fechar o ticket de outro Técnico!', 'danger')
            conn.close()
            return redirect(url_for('manutencoes_list'))
            
        hoje = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        nome_tec = session['usuario_nome']
        
        conn.execute('UPDATE manutencoes SET status_ticket = ?, data_conclusao = ? WHERE id = ?', ('Concluído', hoje, id))
        conn.execute('UPDATE equipamentos SET status = ? WHERE id = ?', ('Ativo', m['id_equipamento']))
        
        # Envia Notificação
        msg = f"✅ BOAS NOTÍCIAS! O conserto do equipamento {m['patrimonio']} foi finalizado por {nome_tec}. Já está Disponível!"
        conn.execute('INSERT INTO notificacoes (id_usuario, mensagem) VALUES (?, ?)', (m['id_usuario'], msg))
        
        registrar_log(conn, "TICKET CONCLUÍDO", f"Finalizou Conserto do equip. {m['patrimonio']}")
        
        conn.commit()
        flash('Ticket Concluído e Cliente Notificado! Equipamento Ativo.', 'success')
    conn.close()
    return redirect(url_for('manutencoes_list'))

@app.route('/manutencoes/<int:id>/rejeitar', methods=['POST'])
def manutencoes_rejeitar(id):
    if session.get('usuario_perfil') == 'usuario':
        return redirect(url_for('manutencoes_list'))
    conn = get_db_connection()
    m = conn.execute('SELECT m.id_usuario, e.patrimonio FROM manutencoes m JOIN equipamentos e ON m.id_equipamento = e.id WHERE m.id = ?', (id,)).fetchone()
    if m:
        conn.execute('UPDATE manutencoes SET status_ticket = ? WHERE id = ?', ('Rejeitado', id))
        msg = f"❌ Sua solicitação para o {m['patrimonio']} não foi aprovada pelo comitê técnico."
        conn.execute('INSERT INTO notificacoes (id_usuario, mensagem) VALUES (?, ?)', (m['id_usuario'], msg))
        registrar_log(conn, "TICKET REJEITADO", f"Rejeitou ticket do equip. {m['patrimonio']}")
        conn.commit()
    conn.close()
    flash('Ticket Rejeitado e Cliente Notificado.', 'danger')
    return redirect(url_for('manutencoes_list'))



# ----------------------------------------------------
# 8. Módulo de Emissão de Relatórios (Acesso Público)
# ----------------------------------------------------
@app.route('/relatorio_geral')
def relatorio_geral():
    conn = get_db_connection()
    
    # Todos os equipamentos
    equipamentos = conn.execute('''
        SELECT e.*, t.nome as tipo_nome, s.nome as setor_nome 
        FROM equipamentos e
        LEFT JOIN tipos_equipamento t ON e.id_tipo = t.id
        LEFT JOIN setores s ON e.id_setor = s.id
        ORDER BY e.status ASC, e.patrimonio ASC
    ''').fetchall()
    
    # Transparência: Apenas Manutenções Concluídas (Segurança)
    manutencoes = conn.execute('''
        SELECT m.*, e.patrimonio, u.nome as tecnico, ua.nome as tecnico_aprovador 
        FROM manutencoes m
        LEFT JOIN equipamentos e ON m.id_equipamento = e.id
        LEFT JOIN usuarios u ON m.id_usuario = u.id
        LEFT JOIN usuarios ua ON m.id_tecnico_aprovador = ua.id
        WHERE m.status_ticket = 'Concluído'
        ORDER BY m.id DESC LIMIT 100
    ''').fetchall()
    
    conn.close()
    data_atual = datetime.now().strftime('%d/%m/%Y às %H:%M:%S')
    return render_template('relatorio_print.html', equipamentos=equipamentos, manutencoes=manutencoes, data_atual=data_atual)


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
