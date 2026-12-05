import type { HTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

export function Cartao({
    className,
    ...resto
}: HTMLAttributes<HTMLDivElement>) {
    return (
        <div
            className={cn(
                "rounded-cartao border border-borda bg-superficie p-4.5 shadow-cartao",
                className,
            )}
            {...resto}
        />
    );
}
