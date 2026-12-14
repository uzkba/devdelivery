import type { HTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

export function Esqueleto({
    className,
    ...resto
}: HTMLAttributes<HTMLDivElement>) {
    return (
        <div
            aria-hidden
            className={cn(
                "animate-pulse rounded-controle bg-borda",
                className,
            )}
            {...resto}
        />
    );
}
