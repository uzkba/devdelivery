import { ChevronRight } from "lucide-react";
import { Link, Navigate } from "react-router-dom";
import { useMediaQuery } from "@/shared/lib/useMediaQuery";
import { SUB_AJUSTES, usePapelAtual } from "./navegacaoAdmin";

export function AjustesMenu() {
    const papel = usePapelAtual();
    const desktop = useMediaQuery("(min-width: 1000px)");
    const itens = SUB_AJUSTES.filter((s) => s.papeis.includes(papel));

    if (desktop && itens.length) return <Navigate to={itens[0].para} replace />;

    return (
        <section className="mt-5">
            <h1 className="text-[28px] font-extrabold">Ajustes</h1>
            <ul className="mt-4 flex list-none flex-col gap-2.5 p-0">
                {itens.map((i) => (
                    <li key={i.para}>
                        <Link
                            to={i.para}
                            className="flex items-center gap-3.5 rounded-[18px] border border-borda bg-superficie px-4 py-3.5"
                        >
                            <b className="flex-1">{i.rotulo}</b>
                            <ChevronRight className="size-5 text-texto-suave" />
                        </Link>
                    </li>
                ))}
            </ul>
        </section>
    );
}
