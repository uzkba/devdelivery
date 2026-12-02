import argparse
import getpass
import secrets
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import SessionLocal
from app.services.redefinicao_service import (
    RedefinicaoOperadorError,
    redefinir_senha_do_operador,
)


def _criar_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Redefine a senha de uma pessoa da equipe direto no banco. "
            "Para o único admin que esqueceu a senha e para emergências."
        )
    )
    parser.add_argument("--login", required=True, help="Login da pessoa.")
    parser.add_argument(
        "--gerar-senha",
        action="store_true",
        help="Gera uma senha aleatória e a exibe uma única vez, em vez de pedir no terminal.",
    )
    return parser


def _obter_senha(gerar: bool) -> str | None:
    if gerar:
        return secrets.token_urlsafe(12)
    senha = getpass.getpass("Nova senha: ")
    if senha != getpass.getpass("Repita a senha: "):
        print("Erro: as senhas não conferem.", file=sys.stderr)
        return None
    return senha


def main(argv: list[str] | None = None) -> int:
    args = _criar_parser().parse_args(argv)

    senha = _obter_senha(args.gerar_senha)
    if senha is None:
        return 1

    with SessionLocal() as db:
        try:
            usuario = redefinir_senha_do_operador(db, args.login, senha)
        except RedefinicaoOperadorError as erro:
            print(f"Erro: {erro}", file=sys.stderr)
            return 1

        print("Senha redefinida com sucesso.")
        print(f"  Pessoa:     {usuario.name}")
        print(f"  Login:      {usuario.login}")
        if args.gerar_senha:
            print(f"  Senha:      {senha}   (anote agora: não será exibida de novo)")
        print()
        print("Os acessos anteriores dessa pessoa deixam de valer na próxima requisição")
        print("e os links de redefinição pendentes foram cancelados.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())