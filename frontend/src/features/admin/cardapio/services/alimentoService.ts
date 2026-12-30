import { httpAdmin } from "@/shared/api/httpAdmin";
import {
    alimentoSchema,
    listaAlimentosSchema,
    type Alimento,
} from "../schemas/alimento";
import { CAMINHO_RECURSO } from "./recursos";

const BASE = CAMINHO_RECURSO.alimentos;

export async function listarAlimentos(): Promise<Alimento[]> {
    return listaAlimentosSchema.parse(
        await httpAdmin<unknown>(`${BASE}?incluir_inativos=true`),
    );
}

export async function buscarAlimento(id: string): Promise<Alimento> {
    return alimentoSchema.parse(await httpAdmin<unknown>(`${BASE}/${id}`));
}

/** Depende da mini-fase de backend (D): PATCH /alimentos/{id}/ativo. */
export async function definirAlimentoAtivo(
    id: string,
    ativo: boolean,
): Promise<Alimento> {
    return alimentoSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}/ativo`, {
            method: "PATCH",
            corpo: { ativo },
        }),
    );
}

export async function definirAlimentoDestaque(
    id: string,
    destaque: boolean,
): Promise<Alimento> {
    return alimentoSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}`, {
            method: "PUT",
            corpo: { destaque },
        }),
    );
}