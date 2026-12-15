import { useMutation, useQueryClient } from "@tanstack/react-query";
import { mensagemDeErro } from "@/shared/api/http";
import { useToast } from "@/shared/components";
import { definirAtivo, definirDestaque } from "../services/acoesRapidasService";
import { definirEsgotado } from "../services/disponibilidadeService";
import type { Recurso } from "../services/recursos";
import { chavesCardapio } from "./chaves";

type Alvo = { recurso: Recurso; id: string };

function useAtualizarAposAcao() {
    const cliente = useQueryClient();
    return (alvo: Alvo) =>
        Promise.all([
            cliente.invalidateQueries({ queryKey: chavesCardapio[alvo.recurso] }),
            cliente.invalidateQueries({
                queryKey: chavesCardapio.disponibilidade(alvo.recurso, alvo.id),
            }),
        ]);
}

export function useAlternarAtivo() {
    const toast = useToast();
    const atualizar = useAtualizarAposAcao();
    return useMutation({
        mutationFn: ({ recurso, id, ativo }: Alvo & { ativo: boolean }) =>
            definirAtivo(recurso, id, ativo),
        onSuccess: (_, alvo) => atualizar(alvo),
        onError: (erro) => toast(mensagemDeErro(erro)),
    });
}

export function useAlternarDestaque() {
    const toast = useToast();
    const atualizar = useAtualizarAposAcao();
    return useMutation({
        mutationFn: ({ recurso, id, destaque }: Alvo & { destaque: boolean }) =>
            definirDestaque(recurso, id, destaque),
        onSuccess: (_, alvo) => atualizar(alvo),
        onError: (erro) => toast(mensagemDeErro(erro)),
    });
}

export function useEsgotarHoje() {
    const toast = useToast();
    const atualizar = useAtualizarAposAcao();
    return useMutation({
        mutationFn: ({ recurso, id, esgotado }: Alvo & { esgotado: boolean }) =>
            definirEsgotado(recurso, id, esgotado),
        onSuccess: (_, alvo) => atualizar(alvo),
        onError: (erro) => toast(mensagemDeErro(erro)),
    });
}