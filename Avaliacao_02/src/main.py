import sys
import argparse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
PATH_ROOT = BASE_DIR.parent
sys.path.append(str(BASE_DIR))

from orquestrador import executar_orquestracao

def main():
    parser = argparse.ArgumentParser(
        description="Ponto de Entrada Principal - Avaliação de Hyperautomação"
    )
    parser.add_argument(
        "--file", "-f",
        type=str,
        default=None,
        help="Caminho de um arquivo local PDF para teste/validação direta (ex: Documentos_do_cliente_03536054250.pdf)"
    )
    parser.add_argument(
        "--no-demo",
        action="store_true",
        help="Desativa a execução em modo demonstração se não houver e-mails não lidos via IMAP"
    )

    args = parser.parse_args()
    executar_orquestracao(arquivo_local=args.file, modo_demo=not args.no_demo)

if __name__ == "__main__":
    main()
