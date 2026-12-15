import { httpAdmin } from "@/shared/api/httpAdmin";
import {
    disponibilidadeSchema,
    regraEntradaSchema,
    type Disponibilidade,
    type RegraEntrada,
} from "../schemas/disponibilidade";
import { CAMINHO_RECURSO, type Recurso } from "./recursos";

const caminho = (recurso: Recurso, id: string) =>
    `${CAMINHO_RECURSO[recurso]}/${id}/disponibilidade`;

export async function lerDisponibilidade(
    recurso: Recurso,
    id: string,
): Promise<Disponibilidade> {
    return disponibilidadeSchema.parse(
        await httpAdmin<unknown>(caminho(recurso, id)),
    );
}

export async function salvarRegra(
    recurso: Recurso,
    id: string,
    regra: RegraEntrada,
): Promise<Disponibilidade> {
    return disponibilidadeSchema.parse(
        await httpAdmin<unknown>(caminho(recurso, id), {
            method: "PUT",
            corpo: regraEntradaSchema.parse(regra),
        }),
    );
}

export async function salvarExcecao(
    recurso: Recurso,
    id: string,
    data: string,
    disponivel: boolean,
): Promise<Disponibilidade> {
    return disponibilidadeSchema.parse(
        await httpAdmin<unknown>(`${caminho(recurso, id)}/excecoes/${data}`, {
            method: "PUT",
            corpo: { disponivel },
        }),
    );
}

export async function removerExcecao(
    recurso: Recurso,
    id: string,
    data: string,
): Promise<void> {
    await httpAdmin<void>(`${caminho(recurso, id)}/excecoes/${data}`, {
        method: "DELETE",
    });
}

export async function definirEsgotado(
    recurso: Recurso,
    id: string,
    esgotado: boolean,
): Promise<Disponibilidade> {
    return disponibilidadeSchema.parse(
        await httpAdmin<unknown>(
            `${CAMINHO_RECURSO[recurso]}/${id}/esgotado`,
            { method: "PATCH", corpo: { esgotado } },
        ),
    );
}