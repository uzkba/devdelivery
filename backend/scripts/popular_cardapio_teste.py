"""Popula o restaurante de desenvolvimento com um cardápio de teste.

Só usa a biblioteca padrão do Python. Pode rodar mais de uma vez: o que já existe
(pelo nome) é reaproveitado, nada é duplicado.

    python backend/scripts/popular_cardapio_teste.py
    python backend/scripts/popular_cardapio_teste.py --token SEU_TOKEN
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ARROZ_ID_PADRAO = "863a3a97-6ef6-41ad-964c-e986cb646799"


class Erro(Exception):
    pass


class Api:
    def __init__(self, base, token):
        self.base = base.rstrip("/")
        self.token = token

    def chamar(self, metodo, caminho, corpo=None):
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        cabecalhos = {"Authorization": f"Bearer {self.token}"}
        if dados is not None:
            cabecalhos["Content-Type"] = "application/json"
        pedido = urllib.request.Request(
            self.base + caminho, data=dados, method=metodo, headers=cabecalhos
        )
        try:
            with urllib.request.urlopen(pedido, timeout=20) as resposta:
                texto = resposta.read().decode("utf-8")
                return json.loads(texto) if texto else None
        except urllib.error.HTTPError as e:
            detalhe = e.read().decode("utf-8", "replace")
            raise Erro(f"{metodo} {caminho} -> {e.code}: {detalhe}") from None
        except urllib.error.URLError as e:
            raise Erro(f"Não consegui falar com {self.base}: {e.reason}") from None


def achar_token(argumento):
    if argumento:
        return argumento
    if os.environ.get("NEXUS_TOKEN"):
        return os.environ["NEXUS_TOKEN"]
    for caminho in (Path("frontend/.env.local"), Path(".env.local")):
        if caminho.exists():
            for linha in caminho.read_text(encoding="utf-8").splitlines():
                if linha.startswith("VITE_DEV_ADMIN_TOKEN="):
                    return linha.split("=", 1)[1].strip().strip("\"'")
    raise Erro(
        "Informe o token com --token, ou deixe VITE_DEV_ADMIN_TOKEN em frontend/.env.local."
    )


def listar_por_nome(api, caminho, chave_itens=None):
    resposta = api.chamar("GET", caminho)
    itens = resposta[chave_itens] if chave_itens else resposta
    return {i["nome"]: i for i in itens}


def popular(api, arroz_id):
    resumo = []

    def registrar(tipo, nome, criado):
        resumo.append(f"  {'criado ' if criado else 'já existia'}  {tipo}: {nome}")

    # ---------------------------------------------------------- categorias
    categorias = api.chamar("GET", "/categorias")

    def categoria(nome, tipo, grupo=None, id_conhecido=None):
        for c in categorias:
            if (id_conhecido and c["id"] == id_conhecido) or (
                c["nome"] == nome and c["tipo"] == tipo
            ):
                registrar("categoria", c["nome"], False)
                return c["id"]
        corpo = {"nome": nome, "tipo": tipo}
        if tipo == "venda":
            corpo["grupo"] = grupo or "prato"
        criada = api.chamar("POST", "/categorias", corpo)
        categorias.append(criada)
        registrar("categoria", nome, True)
        return criada["id"]

    cat_arroz = categoria("Arroz", "composicao", id_conhecido=arroz_id)
    cat_feijao = categoria("Feijão", "composicao")
    cat_mistura = categoria("Mistura", "composicao")
    cat_pratos = categoria("Pratos", "venda", "prato")
    cat_sobremesas = categoria("Sobremesas", "venda", "prato")
    cat_bebidas = categoria("Bebidas", "venda", "bebida")

    # ----------------------------------------------------------- alimentos
    alimentos = listar_por_nome(api, "/alimentos?incluir_inativos=true")

    def alimento(corpo):
        nome = corpo["nome"]
        if nome in alimentos:
            registrar("alimento", nome, False)
        else:
            alimentos[nome] = api.chamar("POST", "/alimentos", corpo)
            registrar("alimento", nome, True)
        return alimentos[nome]["id"]

    arroz_branco = alimento({"nome": "Arroz branco", "categoria_id": cat_arroz})
    arroz_integral = alimento({"nome": "Arroz integral", "categoria_id": cat_arroz})
    feijao_carioca = alimento({"nome": "Feijão carioca", "categoria_id": cat_feijao})
    frango = alimento({"nome": "Frango grelhado", "categoria_id": cat_mistura})
    bife = alimento({"nome": "Bife acebolado", "categoria_id": cat_mistura})

    alimento(
        {
            "nome": "Feijoada Completa",
            "descricao": "Feijoada para uma pessoa, com arroz e couve.",
            "categoria_venda_id": cat_pratos,
            "vendavel_avulso": True,
            "preco_avulso": 28.9,
            "destaque": True,
            "serve_pessoas": 1,
            "porcao_quantidade": 450,
            "porcao_unidade": "g",
            "tempo_preparo_minutos": 40,
            "calorias_kcal": 820,
            "proteina_g": 38.5,
            "carboidrato_g": 70,
            "gordura_g": 40.5,
            "componentes": [
                {"nome": "Feijão preto", "descricao": "Com carnes selecionadas"},
                {"nome": "Arroz branco"},
                {"nome": "Couve refogada"},
            ],
        }
    )
    alimento(
        {
            "nome": "Estrogonofe de Frango",
            "categoria_venda_id": cat_pratos,
            "vendavel_avulso": True,
            "preco_avulso": 24,
            "serve_pessoas": 1,
        }
    )
    pudim = alimento(
        {
            "nome": "Pudim",
            "categoria_venda_id": cat_sobremesas,
            "vendavel_avulso": True,
            "preco_avulso": 4.9,
        }
    )
    suco = alimento(
        {
            "nome": "Suco natural",
            "categoria_venda_id": cat_bebidas,
            "vendavel_avulso": True,
            "preco_avulso": 6,
            "porcao_quantidade": 300,
            "porcao_unidade": "ml",
        }
    )
    refri = alimento(
        {
            "nome": "Refri 2L",
            "categoria_venda_id": cat_bebidas,
            "vendavel_avulso": True,
            "preco_avulso": 9,
            "porcao_quantidade": 2,
            "porcao_unidade": "l",
        }
    )

    # ------------------------------------------------------------ marmitas
    marmitas = listar_por_nome(api, "/admin/marmitas?limite=100", "itens")

    def marmita(corpo):
        nome = corpo["nome"]
        if nome in marmitas:
            registrar("marmita", nome, False)
        else:
            marmitas[nome] = api.chamar("POST", "/admin/marmitas", corpo)
            registrar("marmita", nome, True)
        return marmitas[nome]["id"]

    def pronta(nome, preco, itens, **extra):
        return marmita(
            {
                "nome": nome,
                "tipo": "PRONTA",
                "preco": preco,
                "composicao": [{"alimento_id": a, "quantidade_fixa": 1} for a in itens],
                **extra,
            }
        )

    def personalizavel(nome, preco, tamanho, quantidades, **extra):
        return marmita(
            {
                "nome": nome,
                "tipo": "PERSONALIZAVEL",
                "tamanho": tamanho,
                "preco": preco,
                "categorias": [
                    {"categoria_alimento_id": c, "quantidade_exigida": q}
                    for c, q in quantidades
                ],
                **extra,
            }
        )

    tradicional = pronta(
        "Marmita Tradicional",
        18.9,
        [arroz_branco, feijao_carioca, frango],
        descricao="A marmita do dia a dia.",
        destaque=True,
        calorias_kcal=650,
        proteina_g=35.5,
        carboidrato_g=80,
        gordura_g=18.5,
    )
    fit = pronta("Marmita Fit", 18.9, [arroz_integral, frango])
    bife_id = pronta("Marmita de Bife", 19.9, [arroz_branco, feijao_carioca, bife])
    montada_m = personalizavel(
        "Marmita M montada",
        18.4,
        "M",
        [(cat_arroz, 1), (cat_feijao, 1), (cat_mistura, 1)],
    )
    montada_g = personalizavel(
        "Marmita G montada",
        22.9,
        "G",
        [(cat_arroz, 1), (cat_feijao, 1), (cat_mistura, 2)],
    )

    amanha = (datetime.now().weekday() + 1) % 7
    api.chamar(
        "PUT",
        f"/admin/marmitas/{fit}/disponibilidade",
        {"modo": "PERSONALIZADO", "dias": [amanha]},
    )
    api.chamar("PATCH", f"/admin/marmitas/{montada_g}/esgotado", {"esgotado": True})

    # -------------------------------------------------------------- combos
    combos = listar_por_nome(api, "/admin/combos?limite=100", "itens")

    def combo(corpo):
        nome = corpo["nome"]
        if nome in combos:
            registrar("combo", nome, False)
        else:
            combos[nome] = api.chamar("POST", "/admin/combos", corpo)
            registrar("combo", nome, True)

    combo(
        {
            "nome": "Combo Família",
            "preco": 39.9,
            "destaque": True,
            "itens_marmita": [{"marmita_id": tradicional, "quantidade": 2}],
            "itens_alimento": [
                {"alimento_id": refri, "quantidade": 1},
                {"alimento_id": pudim, "quantidade": 1},
            ],
        }
    )
    combo(
        {
            "nome": "Combo Executivo",
            "preco": 26.9,
            "itens_marmita": [{"marmita_id": montada_m, "quantidade": 1}],
            "itens_alimento": [{"alimento_id": suco, "quantidade": 1}],
        }
    )
    combo(
        {
            "nome": "Combo Casal",
            "preco": 34.9,
            "itens_marmita": [{"marmita_id": bife_id, "quantidade": 2}],
            "itens_alimento": [{"alimento_id": suco, "quantidade": 2}],
        }
    )

    # Marmita de Bife vira inativa DEPOIS de entrar no Combo Casal (item inativo no combo)
    api.chamar("PATCH", f"/admin/marmitas/{bife_id}/ativo", {"ativo": False})
    return resumo


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    analisador = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    analisador.add_argument("--token", help="Token de admin (padrão: frontend/.env.local)")
    analisador.add_argument("--base", default="http://localhost:8000")
    analisador.add_argument("--categoria-arroz", default=ARROZ_ID_PADRAO)
    args = analisador.parse_args()
    try:
        api = Api(args.base, achar_token(args.token))
        resumo = popular(api, args.categoria_arroz)
    except Erro as e:
        print(f"\nERRO: {e}", file=sys.stderr)
        sys.exit(1)
    print("\n".join(resumo))
    print(
        "\nPronto. Em /admin/cardapio, hoje, você deve ver:\n"
        "  Marmitas 5 · Combos 3 · Pratos 3 · Bebidas 2 · Alimentos 10\n"
        "  Estados: Tradicional, M montada, Família, Executivo e os 5 avulsos 'No cardápio';\n"
        "  Fit 'Não serve hoje'; G montada 'Esgotado hoje'; de Bife 'Inativo';\n"
        "  Combo Casal 'Item do combo inativo'  ->  9 de 13 itens aparecem hoje."
    )


if __name__ == "__main__":
    main()