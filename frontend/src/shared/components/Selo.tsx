import type { HTMLAttributes } from "react";
import { cn } from "@/shared/lib/cn";

type Tom = "neutro" | "marca" | "sucesso" | "alerta" | "erro";

const tons: Record<Tom, string> = {
    neutro: "bg-borda text-texto-suave",
    marca: "bg-marca-suave text-marca-forte",
    sucesso: "bg-sucesso-suave text-sucesso",
    alerta: "bg-alerta-suave text-alerta",
    erro: "bg-erro-suave text-erro",
};

export function Selo({
    tom = "neutro",
    className,
    ...resto
}: HTMLAttributes<HTMLSpanElement> & { tom?: Tom }) {
    return (
        <span
            className={cn(
                "inline-flex items-center whitespace-nowrap rounded-[10px] px-2.5 py-1 text-xs font-bold",
                tons[tom],
                className,
            )}
            {...resto}
        />
    );
}
