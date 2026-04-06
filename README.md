# Sistema de Inventário e Suporte de Infraestrutura de TI 💻🔧

> **Projeto de Resolução de Problemas Estruturados** focado em extinguir o problema dos "Ativos Fantasmas" através um fluxo enxuto e prático para analistas de suporte.

Um sistema *MVP* rápido, local e centralizado para gerenciar equipamentos tecnológicos de uma empresa, controlar filiais/setores de uso e registrar históricos técnicos de manutenção para mitigar prejuízos operacionais.

---

## 🚀 Tecnologias Utilizadas (Stack)

O projeto usa o conceito arquitetural **MVC** operando inteiramente de forma responsiva sem demandar a pré-instalação de Softwares pesados de banco em nuvem (Custo Zero de Implantação):

- **Backend:** Python + Flask (Micro-framework dinâmico).
- **Banco de Dados:** SQLite3 (Alojamento local *Serverless*).
- **Frontend:** HTML5, CSS3 Nativo (Root Variables) e Jinja2 Templates.

---

## 📌 Funcionalidades Core (Os 5 CRUDs)

O sistema sustenta totalmente o gerenciamento dos fluxos vitais do suporte com **C**reate, **R**ead, **U**pdate e **D**elete plenos num design limpo:

1. **Gestão de Usuários:** Autenticação restritiva para Perfil Técnico X Admin.
2. **Organograma Setorial:** Localizações controladas para alocação dos hardwares.
3. **Tipologia de Hardwares:** Padronização de nomes como *Switches, Nobreaks, etc*.
4. **Inventário Ativo (Principal):** Painel de todo patrimônio rastreado vs quem está responsável ou seu status atual.
5. **Helpdesk / Tickets:** Registro cronológico de intervenção técnica onde a própria alteração força a atualização lógica do status da máquina no inventário principal.

---

## ⚙️ Como Instalar e Rodar o TCC

Se você estiver inicializando este projeto num computador pela primeira vez, basta verificar se tens o `Python` previamente instalado na máquina e executar os singelos passos no console do VS Code:

### 1. Instalando Dependências do Python
```bash
pip install flask
```

### 2. Inicializando o Banco de Dados (Rodar Apenas Uma Vez)
Para disparar as "Blueprints" das planilhas de infra usando o SQLite, compile a base:
```bash
python database.py
```
*(Um arquivo binário invisível `inventario.db` vai nascer na sua pasta)*

### 3. Subir a Aplicação no Ar
Por fim, inicie o roteador do Flask:
```bash
python app.py
```

### 4. Acessar
No término do passo 3, o console revelará dois links: **um Link Local (http://127.0.0.1:5000)** e e **um Link de Rede Compartilhada** (ex: `192.168.0.x`) para uso mobile da equipe mediante a mesma sub-rede wi-fi!

Acesse no navegador as credenciais matrizes do administrador para usufruir da dashboard:
- **E-mail Corporativo:** `admin@admin.com`
- **Senha Root:** `admin123`

---
*Projeto idealizado e desenvolvido na Disciplina de Resolução de Problemas Estruturados (Março de 2026).* 
