"""
Módulo responsável pelo gerenciamento e organização física dos arquivos nas pastas do ERP e Google Drive.
"""
import os
import shutil
from pathlib import Path
from .gestor_drive import GestorDrive

class GestorArquivos:
    """
    Classe responsável por organizar e mover os arquivos recebidos
    nas pastas do ERP Simulado (Local e Google Drive).
    """
    def __init__(self, base_erp_path: str = None):
        if base_erp_path:
            self.base_dir = Path(base_erp_path).resolve()
        else:
            # Tenta localizar ERP_Portal_Fake ou usa o próprio diretório do projeto
            raiz = Path(__file__).resolve().parents[2]
            erp_fake = raiz.parent / "ERP_Portal_Fake"
            if erp_fake.exists():
                self.base_dir = erp_fake
            else:
                self.base_dir = raiz

        self.dir_downloads = self.base_dir / "Downloads"
        self.dir_ok = self.base_dir / "Documentos_OK"
        self.dir_pendentes = self.base_dir / "Documentos_Pendentes"

        # Conexão opcional com Google Drive
        try:
            self.gestor_drive = GestorDrive()
        except Exception:
            self.gestor_drive = None

    def garantir_estrutura_pastas(self):
        """Cria as pastas Documentos_OK e Documentos_Pendentes localmente e no Google Drive."""
        for pasta in [self.dir_downloads, self.dir_ok, self.dir_pendentes]:
            pasta.mkdir(parents=True, exist_ok=True)
        print(f"[GESTOR ARQUIVOS] Estrutura de pastas mantida: Documentos_OK e Documentos_Pendentes.")

        if self.gestor_drive:
            try:
                self.gestor_drive.garantir_estrutura_pastas_drive()
            except Exception as e:
                print(f"[GESTOR ARQUIVOS] Aviso Google Drive: {e}")


    def mover_para_status(self, arquivos, status_ok: bool) -> list:
        """
        Move um arquivo ou lista de arquivos para Documentos_OK ou Documentos_Pendentes.
        :param arquivos: caminho de arquivo (str ou Path) ou lista de caminhos
        :param status_ok: bool (True -> Documentos_OK, False -> Documentos_Pendentes)
        """
        self.garantir_estrutura_pastas()
        
        if not isinstance(arquivos, list):
            arquivos = [arquivos]

        destino_pasta = self.dir_ok if status_ok else self.dir_pendentes
        status_nome = "Documentos_OK" if status_ok else "Documentos_Pendentes"
        destinos = []

        for item in arquivos:
            path_origem = Path(item).resolve()
            if not path_origem.exists():
                # Tenta buscar em Downloads se apenas o nome do arquivo foi passado
                path_origem = self.dir_downloads / Path(item).name

            if not path_origem.exists():
                print(f"[GESTOR ARQUIVOS] Aviso: Arquivo não localizado para mover: {item}")
                continue

            destino = destino_pasta / path_origem.name
            
            # Se o arquivo já existe no destino, substitui ou move
            if path_origem != destino:
                shutil.move(str(path_origem), str(destino))
                print(f"[GESTOR ARQUIVOS] Arquivo '{path_origem.name}' movido para '{status_nome}'.")

            destinos.append(destino)

            # Repercute a movimentação no Google Drive se configurado
            if self.gestor_drive:
                try:
                    self.gestor_drive.mover_arquivo(path_origem.name, pasta_origem="Downloads", pasta_destino=status_nome, caminho_local=destino)
                except Exception:
                    pass

        return destinos

    def arquivar_documento(self, nome_arquivo: str, pasta_origem: str = "Documentos_OK") -> Path:
        """
        Move o arquivo processado para a pasta Arquivados.
        """
        origem = self.base_dir / pasta_origem / nome_arquivo
        destino = self.dir_arquivados / nome_arquivo

        if not origem.exists():
            origem = self.dir_ok / nome_arquivo

        if not origem.exists():
            print(f"[GESTOR ARQUIVOS] Aviso: Arquivo não encontrado em {pasta_origem}: {nome_arquivo}")
            return None

        shutil.move(str(origem), str(destino))
        print(f"[GESTOR ARQUIVOS] Arquivo '{nome_arquivo}' arquivado com sucesso.")

        if self.gestor_drive:
            try:
                self.gestor_drive.mover_arquivo(nome_arquivo, pasta_origem=pasta_origem, pasta_destino="Arquivados", caminho_local=destino)
            except Exception:
                pass

        return destino
