import { cn } from "@/shared/lib/cn";
import { ABAS, ORDEM_ABAS, type AbaCardapio } from "../utils/abas";

type Props = {
    aba: AbaCardapio;
    contagens: Record<AbaCardapio, number>;
    aoMudar: (aba: AbaCardapio) => void;
};

export function AbasCardapio({ aba, contagens, aoMudar }: Props) {
    return (
        <div
            role="tablist"
            aria-label="Seções do cardápio"
            className="-mx-5 mt-3 flex gap-2 overflow-x-auto px-5 py-0.5 scrollbar-none [&::-webkit-scrollbar]:hidden"
        >
            {ORDEM_ABAS.map((id) => {
                const ativa = id === aba;
                return (
                    <button
                        key={id}
                        id={`aba-${id}`}
                        type="button"
                        role="tab"
                        aria-selected={ativa}
                        aria-controls="painel-cardapio"
                        onClick={() => aoMudar(id)}
                        className={cn(
                            "flex min-h-10.5 shrink-0 items-center gap-2 rounded-controle border px-3.5 text-sm font-bold",
                            ativa
                                ? "border-texto bg-texto text-fundo"
                                : "border-borda bg-superficie",
                        )}
                    >
                        {ABAS[id].rotulo}
                        <span
                            className={cn(
                                "rounded-lg px-1.75 py-px text-xs font-medium",
                                ativa ? "bg-fundo/20" : "bg-fundo text-texto-suave",
                            )}
                        >
                            {contagens[id]}
                        </span>
                    </button>
                );
            })}
        </div>
    );
}