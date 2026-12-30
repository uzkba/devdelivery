import type { ItemCardapio } from "../viewmodels/itemCardapio";
import { semAcento } from "./texto";

export type AbaCardapio = "marmitas" | "combos" | "pratos" | "bebidas" | "alimentos";
export type FiltroCardapio = "hoje" | "fora" | "destaques";

export const ORDEM_ABAS: readonly AbaCardapio[] = [
    "marmitas",
    "combos",
    "pratos",
    "bebidas",
    "alimentos",
];

export const ABAS: Record<AbaCardapio, { rotulo: string; novo: string }> = {
    marmitas: { rotulo: "Marmitas", novo: "Nova marmita" },
    combos: { rotulo: "Combos", novo: "Novo combo" },
    pratos: { rotulo: "Pratos", novo: "Novo prato" },
    bebidas: { rotulo: "Bebidas", novo: "Nova bebida" },
    alimentos: { rotulo: "Alimentos", novo: "Novo alimento" },
};

export const FILTROS: ReadonlyArray<{ id: FiltroCardapio; rotulo: string }> = [
    { id: "hoje", rotulo: "No cardápio hoje" },
    { id: "fora", rotulo: "Fora do cardápio" },
    { id: "destaques", rotulo: "Destaques" },
];

export function pertenceAAba(item: ItemCardapio, aba: AbaCardapio): boolean {
    switch (aba) {
        case "marmitas":
            return item.tipo === "marmita";
        case "combos":
            return item.tipo === "combo";
        case "pratos":
            return item.tipo === "alimento" && item.vendavel && item.grupo === "prato";
        case "bebidas":
            return item.tipo === "alimento" && item.vendavel && item.grupo === "bebida";
        case "alimentos":
            return item.tipo === "alimento";
    }
}

export function passaNoFiltro(
    item: ItemCardapio,
    filtro: FiltroCardapio | null,
): boolean {
    if (filtro === null) return true;
    if (filtro === "destaques") return item.destaque;
    return item.visivelHoje === (filtro === "hoje");
}

export function combinaComBusca(item: ItemCardapio, termo: string): boolean {
    const busca = semAcento(termo.trim());
    return busca === "" || semAcento(item.nome).includes(busca);
}

export function contarPorAba(itens: readonly ItemCardapio[]): Record<AbaCardapio, number> {
    const contagens: Record<AbaCardapio, number> = {
        marmitas: 0,
        combos: 0,
        pratos: 0,
        bebidas: 0,
        alimentos: 0,
    };
    for (const item of itens)
        for (const aba of ORDEM_ABAS)
            if (pertenceAAba(item, aba)) contagens[aba] += 1;
    return contagens;
}

export function resumoDeHoje(itens: readonly ItemCardapio[]): {
    visiveis: number;
    total: number;
} {
    const vendaveis = itens.filter((i) => i.vendavel);
    return {
        visiveis: vendaveis.filter((i) => i.visivelHoje).length,
        total: vendaveis.length,
    };
}