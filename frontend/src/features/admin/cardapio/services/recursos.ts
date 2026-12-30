export type Recurso = "marmitas" | "combos" | "alimentos";

export const CAMINHO_RECURSO: Record<Recurso, string> = {
    marmitas: "/admin/marmitas",
    combos: "/admin/combos",
    alimentos: "/alimentos",
};