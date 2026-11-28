from pathlib import Path

ROUTERS = Path(__file__).resolve().parents[1] / "app" / "routers"


def test_routers_usam_permissoes_e_nao_papeis_fixos():
    com_papel_fixo = sorted(
        arquivo.name
        for arquivo in ROUTERS.glob("*.py")
        if "require_role(" in arquivo.read_text(encoding="utf-8")
    )
    assert com_papel_fixo == [], (
        "Use require_permission(Permissao.X) em vez de require_role: "
        + ", ".join(com_papel_fixo)
    )