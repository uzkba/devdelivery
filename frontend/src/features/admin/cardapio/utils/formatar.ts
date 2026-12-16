const formatoMoeda = new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
});
const formatoNumero = new Intl.NumberFormat("pt-BR", {
    maximumFractionDigits: 2,
});

export const moeda = (valor: number): string => formatoMoeda.format(valor);

export function formatarPorcao(
    quantidade: number | null,
    unidade: string | null,
): string | null {
    if (quantidade === null || unidade === null) return null;
    return `${formatoNumero.format(quantidade)} ${unidade}`;
}