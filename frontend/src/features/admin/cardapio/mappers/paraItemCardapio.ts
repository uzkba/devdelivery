import type { Alimento } from "../schemas/alimento";
import type { Categoria } from "../schemas/categoria";
import type { ComboResumo } from "../schemas/combo";
import type { MarmitaResumo } from "../schemas/marmita";
import { formatarPorcao } from "../utils/formatar";
import type { EstadoItem, ItemCardapio } from "../viewmodels/itemCardapio";

type BaseEstado = {
    ativo: boolean;
    vendavel: boolean;
    esgotado_hoje: boolean;
    serve_hoje: boolean;
    itemInativo?: boolean;
};

export function estadoDoItem(b: BaseEstado): EstadoItem {
    if (!b.ativo) return { tom: "neutro", rotulo: "Inativo" };
    if (!b.vendavel) return { tom: "sucesso", rotulo: "Ativo" };
    if (b.esgotado_hoje) return { tom: "erro", rotulo: "Esgotado hoje" };
    if (b.itemInativo)
        return { tom: "alerta", rotulo: "Item do combo inativo" };
    if (!b.serve_hoje) return { tom: "alerta", rotulo: "Não serve hoje" };
    return { tom: "sucesso", rotulo: "No cardápio" };
}

const juntar = (partes: Array<string | null | undefined>): string =>
    partes.filter((p): p is string => Boolean(p)).join(" · ");

export function itemDeMarmita(m: MarmitaResumo): ItemCardapio {
    const estado = estadoDoItem({ ...m, vendavel: true });
    return {
        chave: `marmitas:${m.id}`,
        id: m.id,
        recurso: "marmitas",
        tipo: "marmita",
        nome: m.nome,
        subtitulo: juntar([
            m.tipo === "PRONTA" ? "Pronta" : "Personalizável",
            m.tamanho,
        ]),
        preco: m.preco,
        imagemUrl: m.imagem_url,
        ativo: m.ativo,
        destaque: m.destaque,
        vendavel: true,
        grupo: null,
        estado,
        visivelHoje: estado.tom === "sucesso",
        esgotadoHoje: m.esgotado_hoje,
        pedidos30d: m.pedidos_30d,
    };
}

export function itemDeCombo(c: ComboResumo): ItemCardapio {
    const estado = estadoDoItem({
        ...c,
        vendavel: true,
        itemInativo: c.possui_item_inativo,
    });
    return {
        chave: `combos:${c.id}`,
        id: c.id,
        recurso: "combos",
        tipo: "combo",
        nome: c.nome,
        subtitulo: c.possui_marmita_personalizavel
            ? "Combo · com marmita personalizável"
            : "Combo",
        preco: c.preco,
        imagemUrl: c.imagem_url,
        ativo: c.ativo,
        destaque: c.destaque,
        vendavel: true,
        grupo: null,
        estado,
        visivelHoje: estado.tom === "sucesso",
        esgotadoHoje: c.esgotado_hoje,
        pedidos30d: c.pedidos_30d,
    };
}

export function itemDeAlimento(
    a: Alimento,
    categorias: ReadonlyMap<string, Categoria>,
): ItemCardapio {
    const vendavel = a.vendavel_avulso;
    const categoriaVenda = a.categoria_venda_id
        ? categorias.get(a.categoria_venda_id)
        : undefined;
    const categoriaComposicao = a.categoria_id
        ? categorias.get(a.categoria_id)
        : undefined;
    const estado = estadoDoItem({ ...a, vendavel });

    const subtitulo = vendavel
        ? juntar([
                categoriaVenda?.nome,
                formatarPorcao(a.porcao_quantidade, a.porcao_unidade),
            ])
        : juntar([
                categoriaComposicao?.nome ?? "Sem categoria de composição",
                a.vegetariano ? "Vegetariano" : null,
            ]);

    return {
        chave: `alimentos:${a.id}`,
        id: a.id,
        recurso: "alimentos",
        tipo: "alimento",
        nome: a.nome,
        subtitulo,
        preco: vendavel ? a.preco_avulso : null,
        imagemUrl: a.imagem_url,
        ativo: a.ativo,
        destaque: a.destaque,
        vendavel,
        grupo: vendavel ? (categoriaVenda?.grupo ?? "prato") : null,
        estado,
        visivelHoje: estado.tom === "sucesso",
        esgotadoHoje: a.esgotado_hoje,
        pedidos30d: a.pedidos_30d,
    };
}
