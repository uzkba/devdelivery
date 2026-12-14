import {
    Banknote,
    ChefHat,
    ClipboardList,
    LayoutDashboard,
    Settings,
    type LucideIcon,
} from "lucide-react";

export type Papel = "admin" | "atendente" | "caixa" | "entregador";

export type ItemNav = {
    para: string;
    rotulo: string;
    icone: LucideIcon;
    papeis: Papel[];
    fim?: boolean;
};
export type SubAjuste = { para: string; rotulo: string; papeis: Papel[] };

// Papéis: confira com backend/tests/matriz_acesso_esperada.txt.
export const ITENS_PRINCIPAIS: ItemNav[] = [
    {
        para: "/admin",
        rotulo: "Hoje",
        icone: LayoutDashboard,
        papeis: ["admin", "atendente", "caixa"],
        fim: true,
    },
    {
        para: "/admin/pedidos",
        rotulo: "Pedidos",
        icone: ClipboardList,
        papeis: ["admin", "atendente", "entregador"],
    },
    {
        para: "/admin/cardapio",
        rotulo: "Cardápio",
        icone: ChefHat,
        papeis: ["admin", "atendente"],
    },
    {
        para: "/admin/caixa",
        rotulo: "Caixa",
        icone: Banknote,
        papeis: ["admin", "caixa"],
    },
];

export const ITEM_AJUSTES = {
    para: "/admin/ajustes",
    rotulo: "Ajustes",
    icone: Settings,
};

export const SUB_AJUSTES: SubAjuste[] = [
    {
        para: "/admin/ajustes/dados",
        rotulo: "Dados e horários",
        papeis: ["admin"],
    },
    { para: "/admin/ajustes/entrega", rotulo: "Entrega", papeis: ["admin"] },
    { para: "/admin/ajustes/equipe", rotulo: "Equipe", papeis: ["admin"] },
    {
        para: "/admin/ajustes/conta",
        rotulo: "Conta",
        papeis: ["admin", "atendente", "caixa", "entregador"],
    },
];

// Stub da F0: até existir o login do staff (início da F1), tudo aparece como admin.
export function usePapelAtual(): Papel {
    return "admin";
}
