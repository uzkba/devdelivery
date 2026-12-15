import { Cartao, Esqueleto } from "@/shared/components";
import {
    useAlimentos,
    useCategorias,
    useCombos,
    useMarmitas,
} from "../hooks/useCardapioAdmin";

/** Página provisória da Parte 1: só prova que a camada de dados fala com a API. */
export function CardapioAdminPage() {
    const consultas = [
        ["Marmitas", useMarmitas()],
        ["Combos", useCombos()],
        ["Alimentos", useAlimentos()],
        ["Categorias", useCategorias()],
    ] as const;

    return (
        <section className="flex flex-col gap-3 py-5">
            <h1 className="font-display text-[28px] font-extrabold">Cardápio</h1>
            {consultas.map(([nome, consulta]) => (
                <Cartao key={nome} className="flex items-center justify-between gap-3">
                    <b>{nome}</b>
                    {consulta.isPending ? (
                        <Esqueleto className="h-5 w-24" />
                    ) : consulta.isError ? (
                        <span className="max-w-[70%] wrap-break-word text-sm text-erro">
                            {consulta.error.message.slice(0, 300)}
                        </span>
                    ) : (
                        <span>{consulta.data.length} itens</span>
                    )}
                </Cartao>
            ))}
        </section>
    );
}