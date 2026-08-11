# 🤖 Avaliação 02 — Hyperautomação de Atendimento e Cadastro Mestre

Sistema automatizado de ponta a ponta para **recebimento, leitura, triagem documental, extração de dados, atualização de cadastro e notificação ao cliente**, integrando protocolos de e-mail (IMAP/SMTP), validação de documentos, planilha mestre (Excel/openpyxl) e armazenamento em nuvem via **Google Drive API v3**.

---

## 📌 Visão Geral da Solução

O projeto resolve o fluxo de atendimento e Onboarding Cadastral de novos clientes no **ERP Portal Fake**:

1. **Monitoramento via IMAP**: Identifica e-mails não lidos (`UNSEEN`) com o assunto `"Cadastro Portal Fake - [CPF]"` e realiza o download dos anexos (PDFs unificados ou documentos avulsos).
2. **Validação Documental Rígida**: Analisa e extrai dados via regex e leitura de conteúdo textual (`pypdf` e `docx`) garantindo a presença dos 3 documentos obrigatórios:
   - 📄 **Ficha de Cadastro** (Nome, CPF, Data de Nascimento, Endereço, E-mail, Telefone).
   - 🪪 **Documento Oficial com Foto** (RG, CPF, CNH, Passaporte com cruzamento de dados).
   - 🏠 **Comprovante de Residência** (Conta de luz, água, fatura ou declaração).
3. **Atualização da Planilha Mestra (`Planilha_Mestra.xlsx`)**: Registra ou atualiza os dados do cliente preservando 100% dos estilos, formatações e cabeçalhos preexistentes.
4. **Organização Física de Arquivos**: Move os anexos para a pasta `Documentos_OK` (se aprovado) ou `Documentos_Pendentes` (se houver divergências/falta de documentos).
5. **Sincronização em Nuvem (Google Drive)**: Reflete a estrutura e movimentação dos arquivos no Google Drive em tempo real.
6. **Notificação de Resposta ao Cliente via SMTP**: Envia um e-mail em formato HTML informando a aprovação do cadastro (`Status OK`) ou detalhando as pendências a serem corrigidas (`Status PENDENTE`).

---

## 🏗️ Estrutura do Projeto

```text
Avaliacao_02/
├── Documentos_OK/            # Arquivos processados com validação OK
├── Documentos_Pendentes/     # Arquivos processados com pendências registradas
├── Downloads/                # Diretório temporário para anexos baixados via IMAP
├── requirements.txt          # Dependências do projeto Python
├── README.md                 # Documentação principal da aplicação
└── src/
    ├── main.py               # Ponto de entrada principal via CLI
    ├── orquestrador.py       # Fluxo completo de automação e orquestração dos módulos
    ├── Planilha_Mestra.xlsx  # Banco de dados em planilha Excel
    ├── credentials.json      # Credenciais da API do Google Drive (OAuth2 / Service Account)
    ├── token.json            # Token de acesso gerado para autenticação Google
    ├── .env                  # Variáveis de ambiente (servidores de e-mail e caminhos)
    ├── processo_atendimento/
    │   ├── leitor_email.py   # Conexão IMAP, filtro de assunto e download de anexos
    │   ├── validador_docs.py # Leitura de PDFs/DOCX, regras de negócio e validação documental
    │   ├── gestor_arquivos.py# Movimentação física de pastas (OK vs Pendentes)
    │   ├── gestor_drive.py   # Sincronização remota via Google Drive API v3
    │   └── resposta_cliente.py# Envio de e-mails de notificação via SMTP (HTML)
    └── processo_organizacao/
        └── planilha_mestra.py# Gerenciador openpyxl da Planilha Mestra
```

---

## ⚡ Pré-requisitos e Instalação

### 1. Requisitos de Ambiente
- Python 3.10 ou superior
- Pip e Virtualenv instalados

### 2. Configuração do Ambiente Virtual
```bash
# Navegar até o diretório da avaliação
cd Avaliacao_02

# Criar o ambiente virtual
python -m venv .venv

# Ativar o ambiente virtual
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (CMD):
.\.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate
```

### 3. Instalação das Dependências
```bash
pip install -r requirements.txt
```

---

## ⚙️ Configuração de Variáveis de Ambiente (`.env`)

Crie ou edite o arquivo `src/.env` com as configurações do servidor de e-mail e Google Drive:

```env
EMAIL_REMETENTE=seu_email@gmail.com
EMAIL_SENHA=sua_senha_de_app_ou_token
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
IMAP_SERVER=imap.gmail.com
ERP_BASE_PATH=../../ERP_Portal_Fake
GOOGLE_DRIVE_FOLDER_ID=seu_folder_id_no_drive
```

> 💡 **Nota**: Para contas Gmail, utilize uma **Senha de App** gerada nas configurações de segurança da Conta Google.

---

## 🚀 Como Executar

### 1. Execução Padrão (Monitoramento IMAP + Fallback Demo)
Executa a automação completa verificando e-mails não lidos na caixa de entrada. Se não houver novos e-mails, aciona o modo demonstração com um documento de teste preexistente.

```bash
python src/main.py
```

### 2. Execução com Arquivo Local (Modo Teste)
Passa um arquivo PDF/DOCX local para validação direta sem necessidade de conectar à caixa de e-mail:

```bash
python src/main.py --file "Documentos_do_cliente_03536054250.pdf"
# ou abreviado:
python src/main.py -f "C:\Caminho\Para\Arquivo.pdf"
```

### 3. Desativar Modo Demonstração
Se desejar rodar estritamente contra a caixa de e-mails (sem rodar o arquivo demo caso não haja e-mails pendentes):

```bash
python src/main.py --no-demo
```

---

## 📋 Regras de Negócio e Validações

| Documento | Dados Obrigatórios / Requisitos | Comportamento em Caso de Falha |
|---|---|---|
| **Ficha de Cadastro** | Nome, CPF, Data de Nascimento, Endereço, E-mail | Registro marcado como `PENDENTE`, alerta por e-mail |
| **Documento com Foto** | RG, CPF, CNH ou Passaporte válido | Registro marcado como `PENDENTE`, solicitando envio de doc oficial |
| **Comprovante de Residência** | Fatura/Conta residencial | Registro marcado como `PENDENTE`, solicitando comprovante recente |
| **Cruzamento de Dados** | Divergência de CPF entre Assunto e Ficha | Notificação com o erro exato |

---

## 📧 Notificação Automatizada

- **Status `OK`**: Envia e-mail em HTML verde confirmando a aprovação do cadastro e inclusão na Planilha Mestra.
- **Status `PENDENTE`**: Envia e-mail em HTML vermelho detalhando item a item o motivo da pendência documental para que o cliente responda com os documentos ajustados.

---

## 🛠️ Tecnologias Utilizadas

- **Linguagem**: Python 3
- **Manipulação de Planilhas**: `openpyxl`, `pandas`
- **Extração e Leitura de Documentos**: `pypdf`, `python-docx`
- **Protocolos de E-mail**: `imaplib`, `smtplib`, `email`
- **Autenticação e Nuvem**: Google Drive API v3 (`google-api-python-client`, `google-auth-oauthlib`)
- **Gestão de Ambiente**: `python-dotenv`
