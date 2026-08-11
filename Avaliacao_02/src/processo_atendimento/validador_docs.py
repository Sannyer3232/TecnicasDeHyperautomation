"""
Módulo responsável pela validação dos documentos recebidos dos clientes
(Ficha de Cadastro, Documento Oficial com Foto e Comprovante de Residência).
Suporta tanto arquivo PDF único (ex: Documentos_Cliente_12345678900.pdf)
quanto arquivos separados (ex: Ficha_Cadastro_..., Documento_Foto_..., Comprovante_residencia_...).
"""
import os
import re
import unicodedata
from pathlib import Path
from pypdf import PdfReader


def _normalizar_texto(texto: str) -> str:
    if not texto:
        return ""
    texto = unicodedata.normalize('NFKD', texto)
    texto = texto.encode('ascii', 'ignore').decode('utf-8')
    return re.sub(r'\s+', ' ', texto).lower().strip()


def _limpar_cpf(cpf: str) -> str:
    if not cpf:
        return ""
    digits = re.sub(r'\D', '', str(cpf))
    if len(digits) > 0 and len(digits) <= 11:
        return digits.zfill(11)
    return digits


class ValidadorDocumentos:
    """
    Classe responsável por validar rigorosamente a presença e a consistência dos dados
    nos 3 documentos obrigatórios:
    1. Ficha de Cadastro (Nome, CPF, Data de Nascimento, Endereço, E-mail, Telefone)
    2. Documento Oficial com Foto (RG/CPF/CNH/Identidade com Nome, CPF e Data de Nascimento)
    3. Comprovante de Residência (Conta/Fatura com Endereço)
    """
    EXTENSOES_PERMITIDAS = {".pdf", ".png", ".jpg", ".jpeg", ".docx"}

    # Palavras-chave para identificação
    KW_FICHA = ["ficha de cadastro", "ficha cadastral", "portal fake"]
    KW_DOC_FOTO = [
        "carteira de identidade", "registro geral", "carteira nacional", 
        "documento de identificação", "documento de identificacao", "secretaria de segurança", 
        "secretaria de seguranca", "ssp", "gov.br", "republica federativa", 
        "república federativa", "identidade", "cnh", "carteira de motorista", 
        "passaporte", "filiação", "filiacao", "validar.iti", "carteira identidade"
    ]
    KW_COMPROVANTE = [
        "comprovante de residência", "comprovante de residencia", "comprovante de endereço", 
        "comprovante de endereco", "conta de luz", "conta de água", "conta de agua", 
        "qualidade da água", "qualidade da agua", "fatura", "histórico de consumo", 
        "distribuidora", "amazonas energia", "aguas de manaus", "águas de manaus", 
        "declaracao de residencia", "declaração de residência", "valor a pagar", "vencimento",
        "demonstrativo de consumo", "comprovante residencial"
    ]

    def validar_documentos(self, caminho_anexos: list, cpf_esperado: str = None, email_remetente: str = None) -> dict:
        """
        Valida se o cliente enviou todos os 3 documentos obrigatórios e se os dados estão consistentes.
        """
        pendencias = []
        documentos_validos = []
        
        tem_ficha = False
        tem_doc_foto = False
        tem_comprovante = False

        dados_extraidos = {
            "cpf": _limpar_cpf(cpf_esperado) if cpf_esperado else "",
            "nome": "",
            "sobrenome": "",
            "data_nascimento": "",
            "endereco": "",
            "email": email_remetente or "",
            "telefone": ""
        }

        if not caminho_anexos:
            return {
                "valido": False,
                "status": "PENDENTE",
                "pendencias": ["Nenhum documento retornado pelo cliente."],
                "observacao": "Nenhum documento retornado pelo cliente.",
                "dados": dados_extraidos
            }

        paths_anexos = [Path(p) for p in caminho_anexos]

        for path in paths_anexos:
            nome_lc = _normalizar_texto(path.name)
            ext = path.suffix.lower()

            if not path.exists():
                pendencias.append(f"Arquivo não localizado: '{path.name}'.")
                continue

            if path.stat().st_size == 0:
                pendencias.append(f"O arquivo '{path.name}' está vazio (0 bytes).")
                continue

            if ext not in self.EXTENSOES_PERMITIDAS:
                pendencias.append(f"Formato '{ext}' do arquivo '{path.name}' não é aceito.")
                continue

            documentos_validos.append(path.name)

            # Identificação via nome do arquivo (ex: Ficha_Cadastro_..., Documento_Foto_..., Comprovante_residencia_..., Documentos_Cliente_...)
            if any(k in nome_lc for k in ["documentos_cliente", "documentos_do_cliente", "pacote_documentos"]):
                # Arquivo unificado contendo os 3 documentos
                tem_ficha = True
                tem_doc_foto = True
                tem_comprovante = True

            if any(k in nome_lc for k in ["ficha_cadastro", "ficha_cadastral", "ficha"]):
                tem_ficha = True
            if any(k in nome_lc for k in ["documento_foto", "identidade", "rg", "cnh"]):
                tem_doc_foto = True
            if any(k in nome_lc for k in ["comprovante_residencia", "comprovante", "residencia", "fatura"]):
                tem_comprovante = True

            # Se for PDF, analisa o conteúdo textual das páginas
            if ext == ".pdf":
                try:
                    reader = PdfReader(path)
                    texto_completo = ""

                    for i, page in enumerate(reader.pages):
                        raw_text = page.extract_text() or ""
                        texto_completo += raw_text + "\n"
                        t_norm = _normalizar_texto(raw_text)

                        # Verifica tipo de página
                        if any(_normalizar_texto(kw) in t_norm for kw in self.KW_FICHA):
                            tem_ficha = True
                        if any(_normalizar_texto(kw) in t_norm for kw in self.KW_DOC_FOTO):
                            tem_doc_foto = True
                        if any(_normalizar_texto(kw) in t_norm for kw in self.KW_COMPROVANTE):
                            tem_comprovante = True

                    # Extração de campos da Ficha de Cadastro
                    self._extrair_campos_texto(texto_completo, dados_extraidos)

                except Exception as e:
                    pendencias.append(f"Erro ao ler PDF '{path.name}': {e}")
            elif ext == ".docx":
                try:
                    import docx
                    doc = docx.Document(path)
                    texto_docx = "\n".join([p.text for p in doc.paragraphs])
                    self._extrair_campos_texto(texto_docx, dados_extraidos)
                    if any(_normalizar_texto(kw) in _normalizar_texto(texto_docx) for kw in self.KW_FICHA):
                        tem_ficha = True
                except Exception:
                    pass

        # Garante fallback de CPF a partir do assunto do email se extraído
        if not dados_extraidos["cpf"] and cpf_esperado:
            dados_extraidos["cpf"] = _limpar_cpf(cpf_esperado)

        # Garante fallback de Email
        if not dados_extraidos["email"] and email_remetente:
            dados_extraidos["email"] = email_remetente

        # -------------------------------------------------------------
        # VALIDAÇÃO DAS REGRAS DE NEGÓCIO E DOCUMENTOS OBRIGATÓRIOS
        # -------------------------------------------------------------
        if not tem_ficha:
            pendencias.append("Ficha de Cadastro não identificada na documentação enviada.")

        if not tem_doc_foto:
            pendencias.append("Documento Oficial com Foto (RG/CPF/CNH) não identificado na documentação enviada.")

        if not tem_comprovante:
            pendencias.append("Comprovante de Residência não identificado na documentação enviada.")

        # Validação de Dados da Ficha
        if not dados_extraidos["nome"]:
            pendencias.append("Nome do cliente não informado na Ficha de Cadastro.")

        if not dados_extraidos["cpf"]:
            pendencias.append("CPF do cliente não informado na Ficha de Cadastro.")
        elif cpf_esperado and _limpar_cpf(cpf_esperado) != dados_extraidos["cpf"]:
            pendencias.append(f"CPF da Ficha ({dados_extraidos['cpf']}) divergente do assunto ({cpf_esperado}).")

        if not dados_extraidos["data_nascimento"]:
            pendencias.append("Data de Nascimento não informada na Ficha de Cadastro / Documento.")

        if not dados_extraidos["endereco"]:
            pendencias.append("Endereço residencial não informado na Ficha / Comprovante.")

        is_valido = (len(pendencias) == 0)
        status = "OK" if is_valido else "PENDENTE"
        observacao = "Documentação completa e dados validados com sucesso." if is_valido else " | ".join(pendencias)

        # Monta nome completo para exibição
        nome_exib = dados_extraidos["nome"]
        if dados_extraidos["sobrenome"]:
            nome_exib = f"{dados_extraidos['nome']} {dados_extraidos['sobrenome']}".strip()

        resultado = {
            "valido": is_valido,
            "status": status,
            "pendencias": pendencias,
            "observacao": observacao,
            "dados": {
                "cpf": dados_extraidos["cpf"],
                "nome": nome_exib,
                "data_nascimento": dados_extraidos["data_nascimento"],
                "endereco": dados_extraidos["endereco"],
                "email": dados_extraidos["email"],
                "telefone": dados_extraidos["telefone"],
                "status": status,
                "observacao": observacao
            }
        }

        print(f"[VALIDADOR DOCS] Resultado: Status={status}. Observação='{observacao}'")
        return resultado

    def _extrair_campos_texto(self, texto: str, dados: dict):
        """Helper para extração via Regex de campos da Ficha de Cadastro"""
        if not texto:
            return

        # 1. Nome
        if not dados.get("nome"):
            m_nome = re.search(r"(?:1\.\s*)?Nome:\s*([^\n|]+)", texto, re.IGNORECASE)
            if m_nome and m_nome.group(1).strip():
                dados["nome"] = m_nome.group(1).strip()

        # 2. Sobrenome
        if not dados.get("sobrenome"):
            m_sobrenome = re.search(r"(?:2\.\s*)?Sobrenome:\s*([^\n|]+)", texto, re.IGNORECASE)
            if m_sobrenome and m_sobrenome.group(1).strip():
                dados["sobrenome"] = m_sobrenome.group(1).strip()

        # 3. CPF
        if not dados.get("cpf"):
            m_cpf = re.search(r"(?:3\.\s*)?CPF:\s*([\d.-]+)", texto, re.IGNORECASE)
            if m_cpf and m_cpf.group(1).strip():
                dados["cpf"] = _limpar_cpf(m_cpf.group(1).strip())
            else:
                m_cpf_gen = re.search(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b", texto)
                if m_cpf_gen:
                    dados["cpf"] = _limpar_cpf(m_cpf_gen.group(0))

        # 4. E-mail
        if not dados.get("email"):
            m_email = re.search(r"(?:4\.\s*)?E-mail:\s*([^\n|]+)", texto, re.IGNORECASE)
            if m_email and "@" in m_email.group(1):
                dados["email"] = m_email.group(1).strip()

        # 5. Telefone
        if not dados.get("telefone"):
            m_tel = re.search(r"(?:5\.\s*)?Telefone:\s*([^\n|]+)", texto, re.IGNORECASE)
            if m_tel and m_tel.group(1).strip():
                dados["telefone"] = m_tel.group(1).strip()

        # 6. Data de Nascimento
        if not dados.get("data_nascimento"):
            m_nasc = re.search(r"(?:6\.\s*)?(?:Data\s+de\s+Nascimento|Nascimento):\s*(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", texto, re.IGNORECASE)
            if m_nasc:
                dados["data_nascimento"] = m_nasc.group(1).strip()
            else:
                # Procura padrão DD/MM/AAAA no texto
                m_data = re.search(r"\b(0[1-9]|[12][0-9]|3[01])/(0[1-9]|1[0-2])/(19|20)\d{2}\b", texto)
                if m_data:
                    dados["data_nascimento"] = m_data.group(0)


        # 7. Endereço
        if not dados.get("endereco"):
            m_end = re.search(r"(?:7\.\s*)?Endereço:\s*([^\n|]+)", texto, re.IGNORECASE)
            if m_end and m_end.group(1).strip():
                dados["endereco"] = m_end.group(1).strip()


def validar_documentos(caminho_anexos, cpf_esperado=None, email_remetente=None):
    validador = ValidadorDocumentos()
    res = validador.validar_documentos(caminho_anexos, cpf_esperado=cpf_esperado, email_remetente=email_remetente)
    return res.get("valido", False)

