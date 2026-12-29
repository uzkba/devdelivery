import type { ZodError } from "zod";

export function errosPorCampo(erro: ZodError): Record<string, string> {
    const mapa: Record<string, string> = {};
    for (const problema of erro.issues) {
        const chave = problema.path.map(String).join(".");
        if (!(chave in mapa)) mapa[chave] = problema.message;
    }
    return mapa;
}