import type { ReactNode } from "react";

type Props = {
    icone?: ReactNode;
    titulo: string;
    descricao?: string;
    acao?: ReactNode;
};

export function EstadoVazio({ icone, titulo, descricao, acao }: Props) {
    return (
        <div className="flex flex-col items-center gap-2 rounded-[22px] border border-dashed border-borda px-5 py-8 text-center text-texto-suave">
            {icone}
            <b className="text-texto">{titulo}</b>
            {descricao && <p className="max-w-sm text-sm">{descricao}</p>}
            {acao}
        </div>
    );
}
