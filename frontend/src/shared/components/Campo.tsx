import { useId, type InputHTMLAttributes, type ReactNode } from "react";
import { cn } from "@/shared/lib/cn";

type Props = InputHTMLAttributes<HTMLInputElement> & {
    rotulo: string;
    erro?: string;
    ajuda?: string;
    sufixo?: ReactNode;
};

export function Campo({
    rotulo,
    erro,
    ajuda,
    sufixo,
    className,
    id,
    ...resto
}: Props) {
    const auto = useId();
    const idCampo = id ?? auto;
    const idMsg = `${idCampo}-msg`;

    return (
        <div className={cn("flex flex-col gap-1.5", className)}>
            <label htmlFor={idCampo} className="text-sm font-medium">
                {rotulo}
            </label>
            <div className="relative">
                <input
                    id={idCampo}
                    aria-invalid={!!erro}
                    aria-describedby={erro || ajuda ? idMsg : undefined}
                    className={cn(
                        "h-12 w-full rounded-campo border bg-superficie px-3.5 text-texto outline-none",
                        "placeholder:text-texto-suave focus:border-marca focus:ring-[3px] focus:ring-marca-suave",
                        erro ? "border-erro" : "border-borda",
                        sufixo && "pr-12",
                    )}
                    {...resto}
                />
                {sufixo && (
                    <span className="absolute inset-y-0 right-3 flex items-center text-texto-suave">
                        {sufixo}
                    </span>
                )}
            </div>
            {(erro || ajuda) && (
                <p
                    id={idMsg}
                    className={cn(
                        "text-xs",
                        erro ? "text-erro" : "text-texto-suave",
                    )}
                >
                    {erro ?? ajuda}
                </p>
            )}
        </div>
    );
}
