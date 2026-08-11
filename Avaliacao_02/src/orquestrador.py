import sys
import os
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PATH_ROOT = BASE_DIR.parent
sys.path.append(str(BASE_DIR))

from processo_atendimento.leitor_email import LeitorEmail
from processo_atendimento.validador_docs import ValidadorDocumentos
from processo_atendimento.gestor_arquivos import GestorArquivos
from processo_atendimento.resposta_cliente import NotificadorCliente
from processo_organizacao.planilha_mestra import GerenciadorPlanilha

def executar_orquestracao(arquivo_local: str = None, modo_demo: bool = True):
    """
    Executa a automação completa de atendimento e cadastro:
    1. Acessa a caixa de e-mail via IMAP e busca e-mails não lidos ("Cadastro Portal Fake - CPF").
    2. Baixa os anexos (PDF único ou arquivos separados).
    3. Valida a presença de todos os 3 documentos (Ficha, Documento com Foto, Comprovante de Residência)
       e realiza o cruzamento de dados (Nome, CPF, Data de Nascimento, Endereço).
    4. Se OK:
       - Adiciona os dados na planilha `src/Planilha_Mestra.xlsx` (Status = OK).
       - Move os arquivos para o diretório `Documentos_OK`.
       - Envia e-mail de resposta de aprovação ao cliente.
    5. Se PENDENTE:
       - Preenche os dados extraídos na planilha `src/Planilha_Mestra.xlsx` (Status = PENDENTE, Observações = pendências).
       - Move os arquivos para o diretório `Documentos_Pendentes`.
       - Envia e-mail de resposta ao cliente com a lista de pendências/observações.
    """
    print("=" * 75)
    print("INICIANDO ORQUESTRAÇÃO HYPERAUTOMAÇÃO - PROCESSAMENTO IMAP E CADASTRO")
    print("=" * 75)

    # 1. Inicialização dos Módulos
    gestor_arquivos = GestorArquivos()
    gestor_arquivos.garantir_estrutura_pastas()

    leitor_email = LeitorEmail(download_dir=gestor_arquivos.dir_downloads)
    validador = ValidadorDocumentos()
    planilha_mestra = GerenciadorPlanilha()
    planilha_mestra.inicializar_planilha()
    notificador = NotificadorCliente()

    itens_para_processar = []

    # 2. Processamento de Arquivo Local (se especificado)
    if arquivo_local:
        path_local = Path(arquivo_local).resolve()
        if path_local.exists():
            print(f"[ORQUESTRADOR] Arquivo local fornecido para processamento: {path_local.name}")
            # Tenta extrair CPF do nome do arquivo
            import re
            m_cpf = re.search(r"(\d{11})", path_local.name)
            cpf_local = m_cpf.group(1) if m_cpf else "03536054250"
            itens_para_processar.append({
                "id": "LOCAL_01",
                "remetente": "cliente@exemplo.com",
                "assunto": f"Cadastro Portal Fake - {cpf_local}",
                "cpf_assunto": cpf_local,
                "anexos": [str(path_local)]
            })

    # 3. Leitura da Caixa de Entrada via IMAP
    if not itens_para_processar:
        print("\n[Etapa 1] Conectando à caixa de e-mail via IMAP...")
        emails_recebidos = leitor_email.ler_emails_pendentes(marcar_como_lido=True)
        if emails_recebidos:
            itens_para_processar.extend(emails_recebidos)

    # 4. Fallback de Demonstração com Arquivo Exemplo do Repositório
    if not itens_para_processar and modo_demo:
        doc_exemplo = PATH_ROOT / "Documentos_do_cliente_03536054250.pdf"
        if doc_exemplo.exists():
            print(f"\n[DEMO] Nenhum e-mail não lido encontrado. Processando arquivo de demonstração: {doc_exemplo.name}")
            itens_para_processar.append({
                "id": "DEMO_01",
                "remetente": "cliente.demo@exemplo.com",
                "assunto": "Cadastro Portal Fake - 03536054250",
                "cpf_assunto": "03536054250",
                "anexos": [str(doc_exemplo)]
            })

    if not itens_para_processar:
        print("\n[ORQUESTRADOR] Nenhum e-mail pendente ou documento para processar no momento.")
        return

    print(f"\n[Etapa 2] Total de solicitações de cadastro para processar: {len(itens_para_processar)}")

    # 5. Iteração e Validação de Cada Solicitação
    for idx, item in enumerate(itens_para_processar, start=1):
        remetente = item.get("remetente", "")
        assunto = item.get("assunto", "")
        cpf_assunto = item.get("cpf_assunto", "")
        anexos = item.get("anexos", [])

        print("\n" + "-" * 60)
        print(f"[{idx}/{len(itens_para_processar)}] Processando: Assunto='{assunto}' | Remetente={remetente}")
        print(f"  Anexos: {[Path(a).name for a in anexos]}")
        print("-" * 60)

        # Validação documental e cruzamento de dados
        res_val = validador.validar_documentos(
            caminho_anexos=anexos,
            cpf_esperado=cpf_assunto,
            email_remetente=remetente
        )

        dados = res_val["dados"]
        status_ok = res_val["valido"]

        print(f"\n  • Status da Validação: {dados['status']}")
        print(f"  • CPF: {dados['cpf']}")
        print(f"  • Nome: {dados['nome']}")
        print(f"  • Observações/Pendências: {dados['observacao']}")

        # a) Atualização na Planilha Mestra
        print("\n  [Planilha Mestra] Atualizando planilha 'src/Planilha_Mestra.xlsx'...")
        planilha_mestra.adicionar_registro(dados)

        # b) Movimentação dos Arquivos para Documentos_OK ou Documentos_Pendentes
        print(f"\n  [Gestor Arquivos] Movendo anexos para {'Documentos_OK' if status_ok else 'Documentos_Pendentes'}...")
        gestor_arquivos.mover_para_status(anexos, status_ok=status_ok)

        # c) Envio do E-mail de Resposta ao Cliente
        print(f"\n  [Notificador] Enviando e-mail de resposta para {dados['email']}...")
        notificador.enviar_resposta_validacao(
            email_destino=dados["email"],
            cpf=dados["cpf"],
            nome_cliente=dados["nome"],
            status_ok=status_ok,
            pendencias=res_val["pendencias"],
            observacao=dados["observacao"]
        )

    print("\n" + "=" * 75)
    print("ORQUESTRAÇÃO CONCLUÍDA COM SUCESSO!")
    print("=" * 75)


def main():
    parser = argparse.ArgumentParser(description="Orquestrador Hyperautomação - Processamento de E-mails IMAP e Cadastro")
    parser.add_argument("--file", type=str, default=None, help="Caminho para arquivo PDF/DOCX local para teste")
    parser.add_argument("--no-demo", action="store_true", help="Desativa o modo demo quando não houver e-mails não lidos")
    args = parser.parse_args()

    executar_orquestracao(arquivo_local=args.file, modo_demo=not args.no_demo)

if __name__ == "__main__":
    main()

