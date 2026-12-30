import type { Recurso } from "../services/recursos";

const raiz = ["admin", "cardapio"] as const;

export const chavesCardapio = {
    raiz,
    categorias: [...raiz, "categorias"] as const,
    alimentos: [...raiz, "alimentos"] as const,
    marmitas: [...raiz, "marmitas"] as const,
    combos: [...raiz, "combos"] as const,
    disponibilidade: (recurso: Recurso, id: string) =>
        [...raiz, "disponibilidade", recurso, id] as const,
};