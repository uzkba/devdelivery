import { useToast } from "@/shared/components";
import type { ItemCardapio } from "../viewmodels/itemCardapio";
import {
    useAlternarAtivo,
    useAlternarDestaque,
    useEsgotarHoje,
} from "./useAcoesRapidas";

export function useAcoesDosItens() {
    const toast = useToast();
    const ativo = useAlternarAtivo();
    const destaque = useAlternarDestaque();
    const esgotar = useEsgotarHoje();

    return {
        alternarAtivo: (item: ItemCardapio) =>
            ativo.mutate(
                { recurso: item.recurso, id: item.id, ativo: !item.ativo },
                {
                    onSuccess: () =>
                        toast(`${item.nome} ${item.ativo ? "desativado" : "ativado"}`),
                },
            ),
        alternarDestaque: (item: ItemCardapio) =>
            destaque.mutate(
                { recurso: item.recurso, id: item.id, destaque: !item.destaque },
                {
                    onSuccess: () =>
                        toast(item.destaque ? "Fora dos destaques" : "Em destaque na Home"),
                },
            ),
        alternarEsgotado: (item: ItemCardapio) =>
            esgotar.mutate(
                { recurso: item.recurso, id: item.id, esgotado: !item.esgotadoHoje },
                {
                    onSuccess: () =>
                        toast(
                            item.esgotadoHoje
                                ? `${item.nome} voltou ao cardápio`
                                : `${item.nome} esgotado hoje`,
                        ),
                },
            ),
    };
}