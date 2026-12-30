type Pagina<T> = { itens: T[]; total: number };

export async function carregarTodas<T>(
    buscarPagina: (deslocamento: number, limite: number) => Promise<Pagina<T>>,
    limite = 100,
    maxPaginas = 20,
): Promise<T[]> {
    const itens: T[] = [];
    for (let i = 0; i < maxPaginas; i++) {
        const pagina = await buscarPagina(itens.length, limite);
        itens.push(...pagina.itens);
        if (pagina.itens.length === 0 || itens.length >= pagina.total) break;
    }
    return itens;
}