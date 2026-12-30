import { lerTokenAdmin } from "@/shared/auth/sessao";
import { http, type OpcoesHttp } from "./http";

export function httpAdmin<T>(
    caminho: string,
    opcoes: Omit<OpcoesHttp, "token"> = {},
): Promise<T> {
    return http<T>(caminho, { ...opcoes, token: lerTokenAdmin() });
}