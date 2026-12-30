import type { Combo, ComboEntrada } from "../schemas/combo";
import type { Marmita, MarmitaEntrada } from "../schemas/marmita";

export function mapearMarmitaParaEntrada(
    m: Marmita,
    alteracoes: Partial<MarmitaEntrada> = {},
): MarmitaEntrada {
    return {
        nome: m.nome,
        descricao: m.descricao,
        tipo: m.tipo,
        tamanho: m.tamanho,
        preco: m.preco,
        ativo: m.ativo,
        destaque: m.destaque,
        calorias_kcal: m.calorias_kcal,
        proteina_g: m.proteina_g,
        carboidrato_g: m.carboidrato_g,
        gordura_g: m.gordura_g,
        categorias: m.categorias.map((c) => ({
            categoria_alimento_id: c.categoria_alimento_id,
            quantidade_exigida: c.quantidade_exigida,
            opcional: c.opcional,
        })),
        composicao: m.composicao.map((c) => ({
            alimento_id: c.alimento_id,
            quantidade_fixa: c.quantidade_fixa,
        })),
        ...alteracoes,
    };
}

export function mapearComboParaEntrada(
    c: Combo,
    alteracoes: Partial<ComboEntrada> = {},
): ComboEntrada {
    return {
        nome: c.nome,
        descricao: c.descricao,
        preco: c.preco,
        ativo: c.ativo,
        destaque: c.destaque,
        itens_marmita: c.itens_marmita.map((i) => ({
            marmita_id: i.marmita_id,
            quantidade: i.quantidade,
        })),
        itens_alimento: c.itens_alimento.map((i) => ({
            alimento_id: i.alimento_id,
            quantidade: i.quantidade,
        })),
        ...alteracoes,
    };
}