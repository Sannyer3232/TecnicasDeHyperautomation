"""
Módulo responsável pelo monitoramento da caixa de entrada via IMAP,
leitura de e-mails de cadastro ("Cadastro Portal Fake - CPF") e download de anexos.
"""
import os
import re
import imaplib
import email
from email.header import decode_header
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def _decode_str(header_val):
    if not header_val:
        return ""
    parts = decode_header(header_val)
    decoded_str = ""
    for content, encoding in parts:
        if isinstance(content, bytes):
            decoded_str += content.decode(encoding or "utf-8", errors="ignore")
        else:
            decoded_str += str(content)
    return decoded_str.strip()


class LeitorEmail:
    """
    Classe responsável por conectar à caixa de entrada via IMAP e monitorar e-mails não lidos (UNSEEN)
    com assunto no formato "Cadastro Portal Fake - CPF".
    """
    def __init__(self, download_dir: Path = None):
        self.imap_server = os.getenv("IMAP_SERVER", "imap.gmail.com")
        self.email_user = os.getenv("EMAIL_REMETENTE")
        self.email_pass = os.getenv("EMAIL_SENHA")

        if download_dir:
            self.download_dir = Path(download_dir).resolve()
        else:
            raiz = Path(__file__).resolve().parents[2]
            erp_fake = raiz.parent / "ERP_Portal_Fake"
            if erp_fake.exists():
                self.download_dir = erp_fake / "Downloads"
            else:
                self.download_dir = raiz / "Downloads"

        self.download_dir.mkdir(parents=True, exist_ok=True)
        try:
            from .gestor_drive import GestorDrive
            self.gestor_drive = GestorDrive()
        except Exception:
            self.gestor_drive = None

    def ler_emails_pendentes(self, marcar_como_lido: bool = True) -> list:
        """
        Busca e-mails NÃO LIDOS (UNSEEN) na caixa de entrada com assunto no formato:
        "Cadastro Portal Fake - CPF" (ex: "Cadastro Portal Fake - 12345678900").
        """
        solicitacoes = []

        if not self.email_user or not self.email_pass:
            print("[LEITOR EMAIL] Credenciais IMAP não encontradas no arquivo .env.")
            return solicitacoes

        try:
            print(f"[LEITOR EMAIL] Conectando a {self.imap_server} para buscar e-mails 'UNSEEN'...")
            mail = imaplib.IMAP4_SSL(self.imap_server)
            mail.login(str(self.email_user), str(self.email_pass))
            mail.select("inbox")

            # Busca por e-mails NÃO LIDOS (UNSEEN) que contenham "Cadastro Portal Fake" ou "Cadastro"
            status, messages = mail.search(None, '(UNSEEN SUBJECT "Cadastro Portal Fake")')
            email_ids = messages[0].split()

            if not email_ids:
                # Busca fallback por "Cadastro"
                status, messages = mail.search(None, '(UNSEEN SUBJECT "Cadastro")')
                email_ids = messages[0].split()

            print(f"[LEITOR EMAIL] Encontrados {len(email_ids)} novos e-mails não lidos de cadastro.")

            for mail_id in email_ids:
                _, msg_data = mail.fetch(mail_id, "(RFC822)")
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        solic = self._processar_mensagem(msg, mail_id.decode())
                        if solic:
                            solicitacoes.append(solic)

                        if marcar_como_lido:
                            mail.store(mail_id, '+FLAGS', '\\Seen')
                            print(f"[LEITOR EMAIL] E-mail ID {mail_id.decode()} marcado como LIDO (\\Seen).")

            mail.close()
            mail.logout()
            return solicitacoes

        except Exception as e:
            print(f"[LEITOR EMAIL] Erro na conexão IMAP: {e}")
            return solicitacoes

    def _processar_mensagem(self, msg, mail_id_str: str = "") -> dict:
        """Processa o e-mail individual, extrai o CPF do assunto e baixa anexos."""
        from_hdr = msg.get("From", "")
        remetente_email = re.search(r"[\w\.-]+@[\w\.-]+", _decode_str(from_hdr))
        remetente = remetente_email.group(0) if remetente_email else from_hdr

        assunto = _decode_str(msg.get("Subject", ""))
        print(f"[LEITOR EMAIL] Processando E-mail ID {mail_id_str} | Assunto: '{assunto}' | Remetente: {remetente}")

        # Extrai CPF do assunto (ex: "Cadastro Portal Fake - 12345678900")
        m_cpf = re.search(r"Cadastro\s+Portal\s+Fake\s*-\s*([\d.-]+)", assunto, re.IGNORECASE)
        cpf_assunto = ""
        if m_cpf:
            cpf_raw = m_cpf.group(1).strip()
            digits = re.sub(r'\D', '', cpf_raw)
            if len(digits) > 0 and len(digits) <= 11:
                cpf_assunto = digits.zfill(11)
            else:
                cpf_assunto = cpf_raw

        anexos_baixados = self.baixar_anexos(msg)

        return {
            "id": mail_id_str,
            "remetente": remetente,
            "assunto": assunto,
            "cpf_assunto": cpf_assunto,
            "anexos": anexos_baixados
        }

    def baixar_anexos(self, mensagem) -> list:
        """
        Baixa todos os anexos do e-mail e salva no diretório de downloads.
        """
        anexos = []
        if not hasattr(mensagem, "walk"):
            return anexos

        for part in mensagem.walk():
            if part.get_content_maintype() == "multipart":
                continue
            if part.get("Content-Disposition") is None:
                continue

            filename = part.get_filename()
            if filename:
                filename = _decode_str(filename)
                caminho_salvo = self.download_dir / filename

                payload = part.get_payload(decode=True)
                if payload:
                    with open(caminho_salvo, "wb") as f:
                        f.write(payload)

                    anexos.append(caminho_salvo)
                    print(f"[LEITOR EMAIL] Anexo baixado: {caminho_salvo.name}")

                    if self.gestor_drive:
                        try:
                            self.gestor_drive.upload_arquivo(caminho_salvo, nome_pasta_destino="Downloads")
                        except Exception:
                            pass

        return anexos


def ler_emails_pendentes():
    leitor = LeitorEmail()
    return leitor.ler_emails_pendentes()

