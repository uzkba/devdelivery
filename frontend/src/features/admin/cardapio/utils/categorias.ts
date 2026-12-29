import type { Alimento } from "../schemas/alimento";
import type { Categoria, Grupo, TipoCategoria } from "../schemas/categoria";

export type SecaoCategoria = "composicao" | Grupo;

export const OPCOES_SECAO = [
    { valor: "composicao", rotulo: "Marmitas" },
    { valor: "prato", rotulo: "Pratos" },
    { valor: "bebida", rotulo: "Bebidas" },
] as const;

export const ROTULO_SECAO: Record<SecaoCategoria, string> = {
    composicao: "Marmitas",
    prato: "Pratos",
    bebida: "Bebidas",
};

export const AJUDA_SECAO: Record<SecaoCategoria, string> = {
    composicao: "Grupos que o cliente usa para montar a marmita, como arroz, feijão e mistura.",
    prato: "Seções do cardápio para pratos e sobremesas vendidos avulsos.",
    bebida: "Seções do cardápio para bebidas vendidas avulsas.",
};

export const secaoDaCategoria = (c: Categoria): SecaoCategoria =>
    c.tipo === "composicao" ? "composicao" : c.grupo === "bebida" ? "bebida" : "prato";

export function tipoEGrupoDaSecao(secao: SecaoCategoria): {
    tipo: TipoCategoria;
    grupo: Grupo | null;
} {
    return secao === "composicao"
        ? { tipo: "composicao", grupo: null }
        : { tipo: "venda", grupo: secao };
}

const porOrdemENome = (a: Categoria, b: Categoria) =>
    a.ordem_exibicao - b.ordem_exibicao || a.nome.localeCompare(b.nome, "pt-BR");

export function categoriasDaSecao(
    categorias: readonly Categoria[],
    secao: SecaoCategoria,
): { ativas: Categoria[]; inativas: Categoria[] } {
    const daSecao = categorias.filter((c) => secaoDaCategoria(c) === secao).sort(porOrdemENome);
    return {
        ativas: daSecao.filter((c) => c.ativo),
        inativas: daSecao.filter((c) => !c.ativo),
    };
}

export function contarAlimentosPorCategoria(
    alimentos: readonly Alimento[],
): Map<string, number> {
    const contagem = new Map<string, number>();
    const somar = (id: string | null) => {
        if (id) contagem.set(id, (contagem.get(id) ?? 0) + 1);
    };
    for (const a of alimentos) {
        somar(a.categoria_id);
        somar(a.categoria_venda_id);
    }
    return contagem;
}

export function proximaOrdem(
    categorias: readonly Categoria[],
    tipo: TipoCategoria,
    grupo: Grupo | null,
): number {
    const mesmas = categorias.filter(
        (c) => c.tipo === tipo && (tipo === "composicao" || (c.grupo ?? "prato") === grupo),
    );
    return mesmas.reduce((maior, c) => Math.max(maior, c.ordem_exibicao), -1) + 1;
}

export function acharNomeEmUso(
    categorias: readonly Categoria[],
    nome: string,
    ignorarId?: string,
): Categoria | undefined {
    const procurado = nome.trim().toLowerCase();
    return categorias.find((c) => c.id !== ignorarId && c.nome.trim().toLowerCase() === procurado);
}

export function mensagemDeNomeEmUso(existente: Categoria): string {
    return existente.ativo
        ? "Já existe uma categoria com esse nome."
        : `Já existe uma categoria inativa com esse nome (em ${ROTULO_SECAO[secaoDaCategoria(existente)]}). Reative-a na lista.`;
}

export const textoItens = (n: number): string => `${n} ${n === 1 ? "item" : "itens"}`;