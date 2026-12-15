export const NOMES_DIA = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"] as const;
export const DIAS_UTEIS = [0, 1, 2, 3, 4] as const;

export function indiceDoDia(data: Date = new Date()): number {
    return (data.getDay() + 6) % 7;
}

export function dataLocalIso(data: Date = new Date()): string {
    const mm = String(data.getMonth() + 1).padStart(2, "0");
    const dd = String(data.getDate()).padStart(2, "0");
    return `${data.getFullYear()}-${mm}-${dd}`;
}

export function resumoDosDias(dias: readonly number[]): string {
    if (dias.length === 0 || dias.length === 7) return "Todos os dias";
    const ordenados = [...dias].sort((a, b) => a - b);
    if (ordenados.join() === DIAS_UTEIS.join()) return "Seg a sex";
    return ordenados.map((d) => NOMES_DIA[d]).join(", ");
}

export function dataCurta(iso: string): string {
    const [, mes, dia] = iso.split("-");
    return `${dia}/${mes}`;
}