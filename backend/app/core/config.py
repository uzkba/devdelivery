import os

CORS_ORIGINS_PADRAO = "http://localhost:5173"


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


CORS_ORIGINS = ler_cors_origins()