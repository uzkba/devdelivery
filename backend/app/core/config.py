import os
from collections.abc import Mapping

CORS_ORIGINS_PADRAO = "http://localhost:5173"
SEGREDO_MINIMO_PRODUCAO = 32

_VERDADEIROS = {"1", "true", "yes", "sim", "on"}
_FALSOS = {"0", "false", "no", "nao", "não", "off"}


def _variaveis(env: Mapping[str, str] | None) -> Mapping[str, str]:
    return os.environ if env is None else env


def ambiente_atual(env: Mapping[str, str] | None = None) -> str:
    return (_variaveis(env).get("DEVDELIVERY_ENV") or "development").strip().lower()


def ler_cors_origins() -> list[str]:
    bruto = os.getenv("CORS_ORIGINS", "")
    if not bruto.strip():
        bruto = CORS_ORIGINS_PADRAO

    origens = [item.strip().rstrip("/") for item in bruto.split(",") if item.strip()]

    for origem in origens:
        if origem == "*":
            raise ValueError(
                "CORS_ORIGINS não aceita '*': a API usa credenciais. "
                "Liste as origens separadas por vírgula."
            )
        if not origem.startswith(("http://", "https://")):
            raise ValueError(
                f"CORS_ORIGINS: origem inválida {origem!r} (use http:// ou https://)."
            )
    return origens


def docs_ativas(env: Mapping[str, str] | None = None) -> bool:
    variaveis = _variaveis(env)
    bruto = (variaveis.get("ENABLE_DOCS") or "").strip().lower()
    if bruto in _VERDADEIROS:
        return True
    if bruto in _FALSOS:
        return False
    if bruto:
        raise ValueError(f"ENABLE_DOCS deve ser true ou false (recebido: {bruto!r}).")
    return ambiente_atual(variaveis) != "production"


def ler_booleano(nome: str, padrao: bool, env: Mapping[str, str] | None = None) -> bool:
    bruto = (_variaveis(env).get(nome) or "").strip().lower()
    if not bruto:
        return padrao
    if bruto in _VERDADEIROS:
        return True
    if bruto in _FALSOS:
        return False
    raise ValueError(f"{nome} deve ser true ou false (recebido: {bruto!r}).")


def problemas_de_configuracao(env: Mapping[str, str] | None = None) -> list[str]:
    variaveis = _variaveis(env)
    producao = ambiente_atual(variaveis) == "production"
    problemas = []

    if not (variaveis.get("DATABASE_URL") or "").strip():
        problemas.append("DATABASE_URL não definida.")

    segredo = (variaveis.get("SECRET_KEY") or "").strip()
    if not segredo:
        problemas.append("SECRET_KEY não definida.")
    elif producao and len(segredo) < SEGREDO_MINIMO_PRODUCAO:
        problemas.append(
            f"SECRET_KEY curta demais para produção (mínimo {SEGREDO_MINIMO_PRODUCAO} caracteres)."
        )

    if producao and not (variaveis.get("CORS_ORIGINS") or "").strip():
        problemas.append("CORS_ORIGINS deve ser definida explicitamente em produção.")

    return problemas


def validar_configuracao(env: Mapping[str, str] | None = None) -> None:
    problemas = problemas_de_configuracao(env)
    if problemas:
        raise RuntimeError("Configuração inválida:\n- " + "\n- ".join(problemas))


validar_configuracao()
CORS_ORIGINS = ler_cors_origins()
DOCS_ATIVAS = docs_ativas()
RATE_LIMIT_ATIVO = ler_booleano("RATE_LIMIT_ENABLED", True)
CONFIAR_X_REAL_IP = ler_booleano("TRUST_X_REAL_IP", False)