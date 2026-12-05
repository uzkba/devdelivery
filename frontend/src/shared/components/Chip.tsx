import type { ButtonHTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { ativo?: boolean };

export function Chip({ ativo, className, type = "button", ...resto }: Props) {
    return (
        <button
            type={type}
            aria-pressed={ativo}
            className={cn(
                "flex h-10.5 shrink-0 items-center gap-2 rounded-full border px-4 font-medium",
                ativo
                    ? "border-texto bg-texto text-fundo"
                    : "border-borda bg-superficie",
                className,
            )}
            {...resto}
        />
    );
}
