import { cn } from "@/shared/lib/cn";

type Opcao<T extends string> = { valor: T; rotulo: string };

type Props<T extends string> = {
    rotulo: string;
    opcoes: ReadonlyArray<Opcao<T>>;
    valor: T;
    aoMudar: (valor: T) => void;
    desabilitado?: boolean;
    rotuloVisivel?: boolean;
    className?: string;
};

export function Segmentado<T extends string>({
    rotulo,
    opcoes,
    valor,
    aoMudar,
    desabilitado,
    rotuloVisivel = true,
    className,
}: Props<T>) {
    return (
        <div className={cn("flex flex-col gap-1.5", className)}>
            <span className={cn("text-sm font-medium", !rotuloVisivel && "sr-only")}>
                {rotulo}
            </span>
            <div
                role="group"
                aria-label={rotulo}
                className="flex gap-1 rounded-controle bg-borda/50 p-1"
            >
                {opcoes.map((opcao) => {
                    const marcada = opcao.valor === valor;
                    return (
                        <button
                            key={opcao.valor}
                            type="button"
                            aria-pressed={marcada}
                            disabled={desabilitado}
                            onClick={() => aoMudar(opcao.valor)}
                            className={cn(
                                "min-h-10 flex-1 rounded-[10px] px-3 text-sm transition-colors",
                                "disabled:cursor-not-allowed disabled:opacity-60",
                                marcada
                                    ? "bg-superficie font-bold shadow-cartao"
                                    : "font-medium text-texto-suave",
                            )}
                        >
                            {opcao.rotulo}
                        </button>
                    );
                })}
            </div>
        </div>
    );
}