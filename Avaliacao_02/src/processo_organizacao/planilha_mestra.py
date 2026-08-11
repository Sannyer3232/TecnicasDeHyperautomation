import re
from pathlib import Path
from datetime import datetime
import openpyxl
from copy import copy

class GerenciadorPlanilha:
    COLUNAS = [
        "CPF",
        "Nome",
        "Data de Nascimento",
        "Endereço",
        "E-mail",
        "Telefone",
        "Status",
        "Data de Processamento",
        "Observações"
    ]

    def __init__(self, caminho_planilha: Path = None):
        if caminho_planilha:
            self.caminho_planilha = Path(caminho_planilha).resolve()
        else:
            self.caminho_planilha = (Path(__file__).resolve().parent.parent / "Planilha_Mestra.xlsx").resolve()

    def inicializar_planilha(self):
        """
        Cria a Planilha Mestra se ela ainda não existir, preservando os cabeçalhos.
        """
        self.caminho_planilha.parent.mkdir(parents=True, exist_ok=True)
        if not self.caminho_planilha.exists():
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Planilha Mestra"
            for col_idx, col_name in enumerate(self.COLUNAS, start=1):
                cell = ws.cell(row=1, column=col_idx, value=col_name)
                cell.font = openpyxl.styles.Font(bold=True)
            wb.save(self.caminho_planilha)
            print(f"[PLANILHA MESTRA] Nova planilha criada em: {self.caminho_planilha}")

    def adicionar_registro(self, dados: dict) -> bool:
        """
        Adiciona ou atualiza um registro na Planilha Mestra usando openpyxl diretamente.
        Preserva 100% da formatação original (fontes, cores, bordas, largura de colunas e estilos).
        """
        self.inicializar_planilha()

        wb = openpyxl.load_workbook(self.caminho_planilha)
        ws = wb.active

        # 1. Ajusta cabeçalhos na linha 1 para garantir nomes sem caracteres corrompidos
        mapa_colunas = {}
        for col_idx, col_name in enumerate(self.COLUNAS, start=1):
            cell_h = ws.cell(row=1, column=col_idx)
            cell_h.value = col_name
            mapa_colunas[col_name] = col_idx


        # 2. Trata CPF
        cpf_raw = str(dados.get("cpf", "") or dados.get("CPF", "")).strip()
        cpf_digits = re.sub(r"\D", "", cpf_raw)
        if len(cpf_digits) > 0 and len(cpf_digits) <= 11:
            cpf_formatado = cpf_digits.zfill(11)
        else:
            cpf_formatado = cpf_raw if cpf_raw else "NÃO INFORMADO"

        nome = dados.get("nome") or dados.get("Nome") or ""
        data_nasc = dados.get("data_nascimento") or dados.get("Data de Nascimento") or ""
        endereco = dados.get("endereco") or dados.get("Endereço") or ""
        email_cli = dados.get("email") or dados.get("E-mail") or ""
        telefone = dados.get("telefone") or dados.get("Telefone") or ""
        status = dados.get("status") or dados.get("Status") or "PENDENTE"
        observacao = dados.get("observacao") or dados.get("Observações") or ""
        data_proc = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        valores_registro = {
            "CPF": cpf_formatado,
            "Nome": nome,
            "Data de Nascimento": data_nasc,
            "Endereço": endereco,
            "E-mail": email_cli,
            "Telefone": telefone,
            "Status": status,
            "Data de Processamento": data_proc,
            "Observações": observacao
        }

        # 3. Busca se o CPF já existe em alguma linha (linha 2 até max_row)
        cpf_col = mapa_colunas.get("CPF", 1)
        linha_alvo = None
        primeira_linha_vazia = None

        for r in range(2, ws.max_row + 1):
            val_cpf_cell = ws.cell(row=r, column=cpf_col).value
            val_nome_cell = ws.cell(row=r, column=mapa_colunas.get("Nome", 2)).value

            # Identifica se a linha é totalmente vazia
            if val_cpf_cell is None and val_nome_cell is None:
                if primeira_linha_vazia is None:
                    primeira_linha_vazia = r
                continue

            cell_val_str = str(val_cpf_cell).strip()
            cell_digits = re.sub(r"\D", "", cell_val_str)
            if len(cell_digits) > 0 and cell_digits.zfill(11) == cpf_formatado:
                linha_alvo = r
                break

        if linha_alvo:
            print(f"[PLANILHA MESTRA] Atualizando registro existente no CPF {cpf_formatado} na linha {linha_alvo}...")
        else:
            # Se não encontrou o CPF, usa a primeira linha vaga a partir da linha 2
            if primeira_linha_vazia is not None:
                linha_alvo = primeira_linha_vazia
            else:
                linha_alvo = ws.max_row + 1
            print(f"[PLANILHA MESTRA] Inserindo novo registro para {nome} (CPF: {cpf_formatado}) na linha {linha_alvo}...")

        # 4. Escreve os dados na linha mantendo a formatação existente
        for col_name, val in valores_registro.items():
            c_idx = mapa_colunas.get(col_name)
            if c_idx:
                cell = ws.cell(row=linha_alvo, column=c_idx)
                
                # Se for uma nova linha e não for a linha 2, herda estilo da linha 2/anterior
                if not cell.value and linha_alvo > 2:
                    ref_cell = ws.cell(row=2, column=c_idx)
                    if ref_cell.font: cell.font = copy(ref_cell.font)
                    if ref_cell.border: cell.border = copy(ref_cell.border)
                    if ref_cell.fill: cell.fill = copy(ref_cell.fill)
                    if ref_cell.alignment: cell.alignment = copy(ref_cell.alignment)

                cell.value = val
                if col_name == "CPF":
                    cell.number_format = '@'

        wb.save(self.caminho_planilha)
        print(f"[PLANILHA MESTRA] Planilha salva com sucesso na linha {linha_alvo}!")
        return True





