import { cn } from "@/shared/lib/cn";

type Props = {
    ligado: boolean;
    aoAlternar: () => void;
    titulo: string;
    descricao?: string;
    className?: string;
};

export function Interruptor({
    ligado,
    aoAlternar,
    titulo,
    descricao,
    className,
}: Props) {
    return (
        <button
            type="button"
            role="switch"
            aria-checked={ligado}
            onClick={aoAlternar}
            className={cn(
                "flex w-full items-center gap-2.5 rounded-[18px] border border-borda bg-superficie px-4 py-3 text-left",
                className,
            )}
        >
            <span
                className={cn(
                    "size-2.5 shrink-0 rounded-full",
                    ligado ? "bg-sucesso" : "bg-texto-suave",
                )}
            />
            <span className="flex-1">
                <b className="block">{titulo}</b>
                {descricao && (
                    <small className="text-[13px] text-texto-suave">
                        {descricao}
                    </small>
                )}
            </span>
            <span
                className={cn(
                    "relative h-7.5 w-13 shrink-0 rounded-[15px] transition-colors",
                    ligado ? "bg-sucesso" : "bg-borda",
                )}
            >
                <span
                    className={cn(
                        "absolute left-0.75 top-0.75 size-6 rounded-full bg-white shadow transition-transform",
                        ligado && "translate-x-5.5",
                    )}
                />
            </span>
        </button>
    );
}
