import { z } from "zod";
import { httpAdmin } from "@/shared/api/httpAdmin";
import {
    categoriaAtualizadaSchema,
    categoriaAtualizarSchema,
    categoriaCriarSchema,
    categoriaSchema,
    type Categoria,
    type CategoriaAtualizada,
    type CategoriaAtualizar,
    type CategoriaCriar,
} from "../schemas/categoria";

const BASE = "/categorias";
const listaSchema = z.array(categoriaSchema);

export async function listarCategorias(): Promise<Categoria[]> {
    return listaSchema.parse(await httpAdmin<unknown>(BASE));
}

export async function criarCategoria(entrada: CategoriaCriar): Promise<Categoria> {
    const { nome, descricao, ordem_exibicao, tipo, grupo } =
        categoriaCriarSchema.parse(entrada);
    return categoriaSchema.parse(
        await httpAdmin<unknown>(BASE, {
            method: "POST",
            corpo: {
                nome,
                ...(descricao ? { descricao } : {}),
                ordem_exibicao,
                tipo,
                ...(grupo ? { grupo } : {}),
            },
        }),
    );
}

export async function atualizarCategoria(
    id: string,
    alteracoes: CategoriaAtualizar,
): Promise<CategoriaAtualizada> {
    return categoriaAtualizadaSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}`, {
            method: "PUT",
            corpo: categoriaAtualizarSchema.parse(alteracoes),
        }),
    );
}

export async function desativarCategoria(id: string): Promise<Categoria> {
    return categoriaSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}`, { method: "DELETE" }),
    );
}