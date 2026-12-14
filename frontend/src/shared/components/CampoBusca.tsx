import { Search } from "lucide-react";
import type { InputHTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

export function CampoBusca({
    className,
    ...resto
}: InputHTMLAttributes<HTMLInputElement>) {
    return (
        <label
            className={cn(
                "flex h-12 items-center gap-2.5 rounded-campo border border-borda bg-superficie px-3.5",
                "focus-within:border-marca focus-within:ring-[3px] focus-within:ring-marca-suave",
                className,
            )}
        >
            <Search className="size-5 shrink-0 text-texto-suave" aria-hidden />
            <input
                type="search"
                className="min-w-0 flex-1 bg-transparent text-texto outline-none placeholder:text-texto-suave"
                {...resto}
            />
        </label>
    );
}
