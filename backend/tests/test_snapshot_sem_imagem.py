import json
from types import SimpleNamespace

from app.model.models import ComboFoodItem, ComboMealBoxItem
from app.services import pedido_snapshot_service as snap

URL = "https://img.teste/restaurante/item/foto.jpg"


def _chaves(obj):
    if isinstance(obj, dict):
        for chave, valor in obj.items():
            yield chave
            yield from _chaves(valor)
    elif isinstance(obj, list):
        for valor in obj:
            yield from _chaves(valor)


def _sem_imagem(snapshot: dict) -> None:
    proibidas = [c for c in _chaves(snapshot) if "imagem" in c.lower() or "image" in c.lower()]
    assert proibidas == []
    assert URL not in json.dumps(snapshot)


def test_snapshot_avulso_nao_leva_imagem(db, alimento_so_venda):
    alimento_so_venda.image_url = URL
    db.flush()

    _sem_imagem(snap.snapshot_avulso(alimento_so_venda))


def test_snapshot_marmita_nao_leva_imagem(db, marmita_pronta):
    marmita_pronta.image_url = URL
    db.flush()

    _sem_imagem(snap.snapshot_marmita(SimpleNamespace(marmita=marmita_pronta, escolhas=())))


def test_snapshot_combo_nao_leva_imagem(db, combo_teste, marmita_pronta, alimento_arroz):
    marmita_pronta.image_url = URL
    alimento_arroz.image_url = URL
    combo_teste.image_url = URL
    db.add(ComboMealBoxItem(combo_id=combo_teste.id, meal_box_id=marmita_pronta.id, quantity=1, position=0))
    db.add(ComboFoodItem(combo_id=combo_teste.id, food_id=alimento_arroz.id, quantity=1, position=0))
    db.flush()
    db.refresh(combo_teste)

    snapshot = snap.snapshot_combo(SimpleNamespace(combo=combo_teste, marmitas=[]))

    assert snapshot["marmitas"] and snapshot["alimentos"]
    _sem_imagem(snapshot)