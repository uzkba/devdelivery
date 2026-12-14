import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Variante = "primario" | "secundario" | "fantasma" | "perigo";
type Tamanho = "sm" | "md" | "lg";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
    variante?: Variante;
    tamanho?: Tamanho;
    carregando?: boolean;
    larguraTotal?: boolean;
    icone?: ReactNode;
};

const variantes: Record<Variante, string> = {
    primario: "bg-marca text-white hover:bg-marca-forte",
    secundario: "border border-borda bg-superficie hover:border-marca",
    fantasma: "text-marca-forte hover:bg-marca-suave",
    perigo: "bg-erro-suave text-erro hover:opacity-80",
};
const tamanhos: Record<Tamanho, string> = {
    sm: "h-9 px-3 text-sm",
    md: "h-11 px-[18px]",
    lg: "h-12 px-5 text-base",
};

export function Botao({
    variante = "primario",
    tamanho = "md",
    carregando,
    larguraTotal,
    icone,
    className,
    children,
    disabled,
    type = "button",
    ...resto
}: Props) {
    return (
        <button
            type={type}
            disabled={disabled || carregando}
            className={cn(
                "inline-flex items-center justify-center gap-2 rounded-controle font-bold transition-colors",
                "disabled:cursor-not-allowed disabled:bg-borda disabled:text-texto-suave",
                variantes[variante],
                tamanhos[tamanho],
                larguraTotal && "w-full",
                className,
            )}
            {...resto}
        >
            {carregando ? (
                <Loader2 className="size-4 animate-spin" aria-hidden />
            ) : (
                icone
            )}
            {children}
        </button>
    );
}
