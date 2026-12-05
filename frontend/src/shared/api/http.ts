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

type Opcoes = Omit<RequestInit, "body"> & {
    corpo?: unknown;
    token?: string | null;
};

export async function http<T>(
    caminho: string,
    { corpo, token, headers, ...resto }: Opcoes = {},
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
        const mensagem =
            typeof detalhe === "string"
                ? detalhe
                : "Algo deu errado. Tente de novo.";
        throw new ErroApi(resposta.status, mensagem, detalhe);
    }
    return dados as T;
}
