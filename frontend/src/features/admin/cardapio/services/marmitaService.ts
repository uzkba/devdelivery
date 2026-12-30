import { httpAdmin } from "@/shared/api/httpAdmin";
import {
    listaMarmitasSchema,
    marmitaEntradaSchema,
    marmitaSchema,
    type Marmita,
    type MarmitaEntrada,
    type MarmitaResumo,
} from "../schemas/marmita";
import { carregarTodas } from "./paginar";
import { CAMINHO_RECURSO } from "./recursos";

const BASE = CAMINHO_RECURSO.marmitas;

export function listarMarmitas(): Promise<MarmitaResumo[]> {
    return carregarTodas(async (deslocamento, limite) =>
        listaMarmitasSchema.parse(
            await httpAdmin<unknown>(
                `${BASE}?limite=${limite}&deslocamento=${deslocamento}`,
            ),
        ),
    );
}

export async function buscarMarmita(id: string): Promise<Marmita> {
    return marmitaSchema.parse(await httpAdmin<unknown>(`${BASE}/${id}`));
}

export async function atualizarMarmita(
    id: string,
    entrada: MarmitaEntrada,
): Promise<Marmita> {
    return marmitaSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}`, {
            method: "PUT",
            corpo: marmitaEntradaSchema.parse(entrada),
        }),
    );
}

export async function definirMarmitaAtiva(
    id: string,
    ativo: boolean,
): Promise<Marmita> {
    return marmitaSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}/ativo`, {
            method: "PATCH",
            corpo: { ativo },
        }),
    );
}