"""
Módulo responsável por enviar respostas por e-mail informando o status da validação documental ao cliente.
"""
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class NotificadorCliente:
    """
    Classe responsável por enviar e-mails de resposta automática aos clientes.
    """
    def __init__(self):
        smtp_server_env = os.getenv("SMTP_SERVER")
        self.smtp_server = smtp_server_env if smtp_server_env else "smtp.gmail.com"

        smtp_port_env = os.getenv("SMTP_PORT")
        if smtp_port_env and smtp_port_env.strip().isdigit():
            self.smtp_port = int(smtp_port_env.strip())
        else:
            self.smtp_port = 587

        self.remetente = os.getenv("EMAIL_REMETENTE")
        self.senha = os.getenv("EMAIL_SENHA")

    def enviar_resposta_validacao(self, email_destino: str, cpf: str, nome_cliente: str, status_ok: bool, pendencias: list = None, observacao: str = None) -> bool:
        """
        Envia e-mail de resposta sobre o status do cadastro (OK ou PENDENTE).
        """
        if not self.remetente or not self.senha:
            print(f"[NOTIFICADOR] Credenciais SMTP ausentes. Simulado envio para {email_destino} (Status: {'OK' if status_ok else 'PENDENTE'}).")
            return True

        if not email_destino or "@" not in email_destino:
            print(f"[NOTIFICADOR] E-mail de destino inválido: '{email_destino}'. Abortando envio.")
            return False

        nome_exib = nome_cliente if nome_cliente else "Prezado(a) Cliente"
        cpf_exib = cpf if cpf else "N/A"

        msg = MIMEMultipart("alternative")
        msg["From"] = self.remetente
        msg["To"] = email_destino

        if status_ok:
            msg["Subject"] = f"Cadastro Aprovado - CPF {cpf_exib}"
            corpo_html = f"""
            <html>
                <body style="font-family: Arial, sans-serif; color: #333;">
                    <div style="background-color: #f4f6f8; padding: 20px; border-radius: 8px;">
                        <h2 style="color: #2e7d32; margin-top: 0;">Cadastro Aprovado e Concluído!</h2>
                        <p>Olá, <strong>{nome_exib}</strong>,</p>
                        <p>Analisamos a documentação enviada para o CPF <strong>{cpf_exib}</strong> e confirmamos que todos os 3 documentos obrigatórios foram validados com sucesso:</p>
                        <ul>
                            <li>Ficha de Cadastro</li>
                            <li>Documento Oficial com Foto (Nome, CPF e Data de Nascimento)</li>
                            <li>Comprovante de Residência</li>
                        </ul>
                        <p>Os seus dados foram devidamente registrados na <strong>Planilha Mestra</strong>.</p>
                        <br>
                        <p style="font-size: 12px; color: #777;">Atenciosamente,<br><strong>Equipe de Hyperautomação - Portal Fake</strong></p>
                    </div>
                </body>
            </html>
            """
        else:
            msg["Subject"] = f"Pendência no Cadastro - CPF {cpf_exib}"
            itens_pendentes = "".join([f"<li style='margin-bottom: 5px;'>{item}</li>" for item in (pendencias or [observacao or "Documentação incompleta"])])
            corpo_html = f"""
            <html>
                <body style="font-family: Arial, sans-serif; color: #333;">
                    <div style="background-color: #fff4f4; padding: 20px; border-radius: 8px; border: 1px solid #ffcdd2;">
                        <h2 style="color: #c62828; margin-top: 0;">Pendência na Documentação Enviada</h2>
                        <p>Olá, <strong>{nome_exib}</strong>,</p>
                        <p>Analisamos o envio da sua documentação referente ao CPF <strong>{cpf_exib}</strong> e identificamos as seguintes pendências/inconsistências:</p>
                        <ul style="color: #b71c1c;">
                            {itens_pendentes}
                        </ul>
                        <p>Por favor, responda a este e-mail anexando os documentos e dados corrigidos para darmos prosseguimento ao seu cadastro.</p>
                        <br>
                        <p style="font-size: 12px; color: #777;">Atenciosamente,<br><strong>Equipe de Hyperautomação - Portal Fake</strong></p>
                    </div>
                </body>
            </html>
            """

        msg.attach(MIMEText(corpo_html, "html"))

        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.remetente, self.senha)
                server.send_message(msg)
                print(f"[NOTIFICADOR] E-mail de resposta ({'OK' if status_ok else 'PENDENTE'}) enviado para {email_destino}.")
                return True
        except Exception as e:
            print(f"[NOTIFICADOR] Falha ao enviar e-mail para {email_destino}: {e}")
            return False


def enviar_resposta_cliente(email_destino, cpf="", nome="", aprovado=True, mensagem="", pendencias=None):
    notificador = NotificadorCliente()
    return notificador.enviar_resposta_validacao(
        email_destino=email_destino,
        cpf=cpf,
        nome_cliente=nome,
        status_ok=aprovado,
        pendencias=pendencias,
        observacao=mensagem
    )