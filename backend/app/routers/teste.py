from fastapi import APIRouter, Depends

from app.api.depedencias import require_permission
from app.core.permissoes import Permissao
from app.schemas.autenticacao_schemas import AuthenticatedUser

router = APIRouter(tags=["teste"])


@router.get("/teste-admin/")
def rota_protegida(current_user: AuthenticatedUser = Depends(require_permission(Permissao.EQUIPE_GERENCIAR))):
    return {"mensagem": f"Acesso liberado! Você é {current_user.name} ({current_user.role})"}
