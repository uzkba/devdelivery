import { httpAdmin } from "@/shared/api/httpAdmin";
import {
    comboEntradaSchema,
    comboSchema,
    listaCombosSchema,
    type Combo,
    type ComboEntrada,
    type ComboResumo,
} from "../schemas/combo";
import { carregarTodas } from "./paginar";
import { CAMINHO_RECURSO } from "./recursos";

const BASE = CAMINHO_RECURSO.combos;

export function listarCombos(): Promise<ComboResumo[]> {
    return carregarTodas(async (deslocamento, limite) =>
        listaCombosSchema.parse(
            await httpAdmin<unknown>(
                `${BASE}?limite=${limite}&deslocamento=${deslocamento}`,
            ),
        ),
    );
}

export async function buscarCombo(id: string): Promise<Combo> {
    return comboSchema.parse(await httpAdmin<unknown>(`${BASE}/${id}`));
}

export async function atualizarCombo(
    id: string,
    entrada: ComboEntrada,
): Promise<Combo> {
    return comboSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}`, {
            method: "PUT",
            corpo: comboEntradaSchema.parse(entrada),
        }),
    );
}

export async function definirComboAtivo(
    id: string,
    ativo: boolean,
): Promise<Combo> {
    return comboSchema.parse(
        await httpAdmin<unknown>(`${BASE}/${id}/ativo`, {
            method: "PATCH",
            corpo: { ativo },
        }),
    );
}