import {
    useMutation,
    useQueryClient,
    type QueryClient,
} from "@tanstack/react-query";
import { mensagemDeErro } from "@/shared/api/http";
import { useToast } from "@/shared/components";
import { definirAtivo, definirDestaque } from "../services/acoesRapidasService";
import { definirEsgotado } from "../services/disponibilidadeService";
import type { Recurso } from "../services/recursos";
import { chavesCardapio } from "./chaves";

type Alvo = { recurso: Recurso; id: string };
type Campos = Partial<{ ativo: boolean; destaque: boolean; esgotado_hoje: boolean }>;

const CHAVE_ACAO = ["admin", "cardapio", "acao"] as const;

function aplicarNoCache(
    cliente: QueryClient,
    recurso: Recurso,
    id: string,
    campos: Campos,
) {
    cliente.setQueryData<ReadonlyArray<{ id: string }>>(
        chavesCardapio[recurso],
        (lista) =>
            lista?.map((item) => (item.id === id ? { ...item, ...campos } : item)),
    );
}

function useAcaoNoItem<V extends Alvo>(
    executar: (variaveis: V) => Promise<void>,
    campos: (variaveis: V) => Campos,
) {
    const cliente = useQueryClient();
    const toast = useToast();

    return useMutation({
        mutationKey: CHAVE_ACAO,
        mutationFn: executar,
        onMutate: async (v: V) => {
            const chave = chavesCardapio[v.recurso];
            await cliente.cancelQueries({ queryKey: chave });
            const anterior = cliente.getQueryData(chave);
            aplicarNoCache(cliente, v.recurso, v.id, campos(v));
            return { anterior };
        },
        onError: (erro, v, contexto) => {
            if (contexto)
                cliente.setQueryData(chavesCardapio[v.recurso], contexto.anterior);
            toast(mensagemDeErro(erro));
        },
        onSettled: (_dados, _erro, v) => {
            if (cliente.isMutating({ mutationKey: CHAVE_ACAO }) > 1) return;
            return Promise.all([
                cliente.invalidateQueries({ queryKey: chavesCardapio[v.recurso] }),
                cliente.invalidateQueries({
                    queryKey: chavesCardapio.disponibilidade(v.recurso, v.id),
                }),
            ]);
        },
    });
}

export const useAlternarAtivo = () =>
    useAcaoNoItem<Alvo & { ativo: boolean }>(
        ({ recurso, id, ativo }) => definirAtivo(recurso, id, ativo),
        ({ ativo }) => ({ ativo }),
    );

export const useAlternarDestaque = () =>
    useAcaoNoItem<Alvo & { destaque: boolean }>(
        ({ recurso, id, destaque }) => definirDestaque(recurso, id, destaque),
        ({ destaque }) => ({ destaque }),
    );

export const useEsgotarHoje = () =>
    useAcaoNoItem<Alvo & { esgotado: boolean }>(
        async ({ recurso, id, esgotado }) => {
            await definirEsgotado(recurso, id, esgotado);
        },
        ({ esgotado }) => ({ esgotado_hoje: esgotado }),
    );