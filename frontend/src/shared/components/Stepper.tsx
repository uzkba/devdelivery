type Props = {
    valor: number;
    aoMudar: (novo: number) => void;
    nome: string;
    max?: number;
};

export function Stepper({ valor, aoMudar, nome, max = 99 }: Props) {
    return (
        <div className="flex h-11 shrink-0 items-center rounded-controle bg-marca-suave">
            <button
                type="button"
                aria-label={`Remover ${nome}`}
                onClick={() => aoMudar(valor - 1)}
                className="h-11 w-10 text-xl font-bold text-marca-forte"
            >
                −
            </button>
            <span className="min-w-4.5 text-center font-bold">{valor}</span>
            <button
                type="button"
                aria-label={`Adicionar ${nome}`}
                disabled={valor >= max}
                onClick={() => aoMudar(valor + 1)}
                className="h-11 w-10 text-xl font-bold text-marca-forte disabled:opacity-40"
            >
                +
            </button>
        </div>
    );
}
