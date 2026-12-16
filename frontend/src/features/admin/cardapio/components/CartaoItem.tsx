import { Star, Utensils } from "lucide-react";
import { Alternador, Botao, Selo } from "@/shared/components";
import { cn } from "@/shared/lib/cn";
import { moeda } from "../utils/formatar";
import type { ItemCardapio, TipoItem } from "../viewmodels/itemCardapio";

const tonsMiniatura: Record<TipoItem, string> = {
    marmita: "bg-marca-suave text-marca-forte",
    combo: "bg-sucesso-suave text-sucesso",
    alimento: "bg-alerta-suave text-alerta",
};

type Props = {
    item: ItemCardapio;
    aoAbrir: (item: ItemCardapio) => void;
    aoAlternarAtivo: (item: ItemCardapio) => void;
    aoAlternarDestaque: (item: ItemCardapio) => void;
    aoAlternarEsgotado: (item: ItemCardapio) => void;
};

export function CartaoItem({
    item,
    aoAbrir,
    aoAlternarAtivo,
    aoAlternarDestaque,
    aoAlternarEsgotado,
}: Props) {
    const { pedidos30d } = item;
    const mostrarRodape = item.vendavel && (pedidos30d !== null || item.ativo);

    return (
        <li
            className={cn(
                "relative grid grid-cols-[64px_1fr_auto] items-center gap-x-3 gap-y-1 rounded-[22px] border border-borda bg-superficie p-3.5 transition-colors",
                "hover:border-marca focus-within:border-marca",
                !item.ativo && "opacity-70",
            )}
        >
            {item.imagemUrl ? (
                <img
                    src={item.imagemUrl}
                    alt=""
                    loading="lazy"
                    className="size-16 rounded-2xl object-cover"
                />
            ) : (
                <div
                    aria-hidden
                    className={cn(
                        "grid size-16 place-items-center rounded-2xl",
                        tonsMiniatura[item.tipo],
                    )}
                >
                    <Utensils className="size-6.5" />
                </div>
            )}

            <div className="min-w-0">
                <button
                    type="button"
                    onClick={() => aoAbrir(item)}
                    className="block text-left font-display text-[17px] font-extrabold leading-tight after:absolute after:inset-0 after:content-['']"
                >
                    {item.nome}
                </button>
                <p className="mt-0.5 text-[13px] text-texto-suave">{item.subtitulo}</p>
                <div className="mt-1.5 flex flex-wrap items-center gap-2">
                    {item.preco !== null && (
                        <span className="font-display text-[17px] font-extrabold">
                            {moeda(item.preco)}
                        </span>
                    )}
                    <Selo tom={item.estado.tom}>{item.estado.rotulo}</Selo>
                </div>
            </div>

            <div className="relative z-10 flex flex-col items-end gap-0.5">
                {item.vendavel && (
                    <button
                        type="button"
                        aria-pressed={item.destaque}
                        aria-label={`Destaque: ${item.nome}`}
                        onClick={() => aoAlternarDestaque(item)}
                        className={cn(
                            "grid size-11 place-items-center rounded-controle",
                            item.destaque ? "text-marca" : "text-texto-suave",
                        )}
                    >
                        <Star
                            className={cn("size-5.5", item.destaque && "fill-current")}
                            aria-hidden
                        />
                    </button>
                )}
                <Alternador
                    ligado={item.ativo}
                    aoAlternar={() => aoAlternarAtivo(item)}
                    rotulo={`Ativo: ${item.nome}`}
                />
            </div>

            {mostrarRodape && (
                <div className="relative z-10 col-span-full mt-1.5 flex items-center justify-between gap-2.5 border-t border-borda pt-2.5 text-[13px] text-texto-suave">
                    <span>
                        {pedidos30d !== null &&
                            `${pedidos30d} ${pedidos30d === 1 ? "pedido" : "pedidos"} em 30 dias`}
                    </span>
                    {item.ativo && (
                        <Botao
                            variante="secundario"
                            tamanho="sm"
                            onClick={() => aoAlternarEsgotado(item)}
                        >
                            {item.esgotadoHoje ? "Voltar hoje" : "Esgotar hoje"}
                        </Botao>
                    )}
                </div>
            )}
        </li>
    );
}