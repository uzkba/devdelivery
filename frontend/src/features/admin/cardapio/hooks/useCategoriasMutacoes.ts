import { useMutation, useQueryClient } from "@tanstack/react-query";
import type { CategoriaAtualizar, CategoriaCriar } from "../schemas/categoria";
import {
    atualizarCategoria,
    criarCategoria,
    desativarCategoria,
} from "../services/categoriaService";
import { chavesCardapio } from "./chaves";

function useRelerCardapio() {
    const cliente = useQueryClient();
    return () => cliente.invalidateQueries({ queryKey: chavesCardapio.raiz });
}

export function useCriarCategoria() {
    const reler = useRelerCardapio();
    return useMutation({
        mutationFn: (entrada: CategoriaCriar) => criarCategoria(entrada),
        onSuccess: reler,
    });
}

export function useAtualizarCategoria() {
    const reler = useRelerCardapio();
    return useMutation({
        mutationFn: ({ id, alteracoes }: { id: string; alteracoes: CategoriaAtualizar }) =>
            atualizarCategoria(id, alteracoes),
        onSuccess: reler,
    });
}

export function useDesativarCategoria() {
    const reler = useRelerCardapio();
    return useMutation({
        mutationFn: (id: string) => desativarCategoria(id),
        onSuccess: reler,
    });
}