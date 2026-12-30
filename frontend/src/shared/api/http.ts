const BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export class ErroApi extends Error {
    status: number;
    detalhe?: unknown;

    constructor(status: number, message: string, detalhe?: unknown) {
        super(message);
        this.status = status;
        this.detalhe = detalhe;
    }
}

export type OpcoesHttp = Omit<RequestInit, "body"> & {
    corpo?: unknown;
    token?: string | null;
};

const MENSAGEM_PADRAO = "Algo deu errado. Tente de novo.";

function mensagemDoDetalhe(detalhe: unknown): string {
    if (typeof detalhe === "string") return detalhe;
    if (Array.isArray(detalhe)) {
        const mensagens = detalhe
            .map((d) => (typeof d?.msg === "string" ? d.msg : ""))
            .filter((m) => m.startsWith("Value error, "))
            .map((m) => m.replace("Value error, ", ""));
        if (mensagens.length > 0) return mensagens.join(" ");
    }
    return MENSAGEM_PADRAO;
}

export function mensagemDeErro(erro: unknown): string {
    if (erro instanceof ErroApi) return erro.message;
    if (erro instanceof TypeError) return "Não foi possível falar com o servidor.";
    return MENSAGEM_PADRAO;
}

export async function http<T>(
    caminho: string,
    { corpo, token, headers, ...resto }: OpcoesHttp = {},
): Promise<T> {
    const resposta = await fetch(`${BASE}${caminho}`, {
        ...resto,
        headers: {
            ...(corpo !== undefined
                ? { "Content-Type": "application/json" }
                : {}),
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
            ...headers,
        },
        body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
    });

    if (resposta.status === 204) return undefined as T;

    const dados = await resposta.json().catch(() => null);
    if (!resposta.ok) {
        const detalhe = dados?.detail;
        throw new ErroApi(resposta.status, mensagemDoDetalhe(detalhe), detalhe);
    }
    return dados as T;
}