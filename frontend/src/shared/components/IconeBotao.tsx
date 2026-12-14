import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router-dom";

type Props = Omit<ButtonHTMLAttributes<HTMLButtonElement>, "children"> & {
    rotulo: string;
    badge?: number;
    para?: string;
    children: ReactNode;
};

const classe =
    "relative grid size-11 shrink-0 place-items-center rounded-controle border border-borda bg-superficie";

export function IconeBotao({
    rotulo,
    badge = 0,
    para,
    children,
    ...resto
}: Props) {
    const conteudo = (
        <>
            {children}
            {badge > 0 && (
                <span className="absolute -right-1.5 -top-1.5 grid h-5 min-w-5 place-items-center rounded-[10px] bg-marca px-1.25 text-[11px] font-bold text-white">
                    {badge}
                </span>
            )}
        </>
    );
    if (para)
        return (
            <Link to={para} aria-label={rotulo} className={classe}>
                {conteudo}
            </Link>
        );
    return (
        <button type="button" aria-label={rotulo} className={classe} {...resto}>
            {conteudo}
        </button>
    );
}
