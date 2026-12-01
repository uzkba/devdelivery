from app.core.seguranca import create_access_token, decode_access_token, sessao_confere


def test_token_sem_tv_conta_como_versao_zero():
    payload = decode_access_token(create_access_token({"sub": "x"}))
    assert sessao_confere(payload, 0)
    assert not sessao_confere(payload, 1)


def test_token_com_tv_antigo_deixa_de_valer():
    payload = decode_access_token(create_access_token({"sub": "x", "tv": 2}))
    assert sessao_confere(payload, 2)
    assert not sessao_confere(payload, 3)