import re

SENHA_MIN_CARACTERES = 8
SENHA_MAX_BYTES = 72
PADRAO_LOGIN = re.compile(r"^[A-Za-z0-9._@+-]{3,60}$")


def motivo_login_invalido(login: str) -> str | None:
    if not PADRAO_LOGIN.match(login):
        return (
            "O login deve ter de 3 a 60 caracteres, usando apenas letras, "
            "números e . _ @ + -"
        )
    return None


def motivo_senha_invalida(senha: str) -> str | None:
    if len(senha) < SENHA_MIN_CARACTERES:
        return f"A senha deve ter ao menos {SENHA_MIN_CARACTERES} caracteres."
    if len(senha.encode("utf-8")) > SENHA_MAX_BYTES:
        return f"A senha deve ter no máximo {SENHA_MAX_BYTES} bytes."
    return None