import { useMemo } from "react";
import {
    itemDeAlimento,
    itemDeCombo,
    itemDeMarmita,
} from "../mappers/paraItemCardapio";
import type { ItemCardapio } from "../viewmodels/itemCardapio";
import {
    useAlimentos,
    useCategorias,
    useCombos,
    useMarmitas,
} from "./useCardapioAdmin";

export function useListagemCardapio() {
    const marmitas = useMarmitas();
    const combos = useCombos();
    const alimentos = useAlimentos();
    const categorias = useCategorias();

    const consultas = [marmitas, combos, alimentos, categorias];
    const carregando = consultas.some((c) => c.isPending);
    const erro = consultas.find((c) => c.isError)?.error ?? null;

    const itens = useMemo<ItemCardapio[]>(() => {
        if (!marmitas.data || !combos.data || !alimentos.data || !categorias.data)
            return [];
        const porId = new Map(categorias.data.map((c) => [c.id, c]));
        return [
            ...marmitas.data.map(itemDeMarmita),
            ...combos.data.map(itemDeCombo),
            ...alimentos.data.map((a) => itemDeAlimento(a, porId)),
        ];
    }, [marmitas.data, combos.data, alimentos.data, categorias.data]);

    const recarregar = () => {
        for (const consulta of consultas) if (consulta.isError) void consulta.refetch();
    };

    return { itens, carregando, erro, recarregar };
}