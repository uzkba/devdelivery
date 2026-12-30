import { cn } from "@/shared/lib/cn";

type Props = {
    ligado: boolean;
    aoAlternar: () => void;
    rotulo: string;
    className?: string;
};

export function Alternador({ ligado, aoAlternar, rotulo, className }: Props) {
    return (
        <button
            type="button"
            role="switch"
            aria-checked={ligado}
            aria-label={rotulo}
            onClick={aoAlternar}
            className={cn(
                "grid min-h-11 min-w-11 place-items-center rounded-controle",
                className,
            )}
        >
            <span
                className={cn(
                    "relative block h-7.5 w-13 rounded-[15px] transition-colors",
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