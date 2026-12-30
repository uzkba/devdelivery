import { X } from "lucide-react";
import { useEffect, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";
import { cn } from "@/shared/lib/cn";

type Props = {
    aberta: boolean;
    aoFechar: () => void;
    titulo: string;
    children: ReactNode;
    rodape?: ReactNode;
};

export function Folha({ aberta, aoFechar, titulo, children, rodape }: Props) {
    const painel = useRef<HTMLDivElement>(null);
    const aoFecharRef = useRef(aoFechar);

    useEffect(() => {
        aoFecharRef.current = aoFechar;
    });

    useEffect(() => {
        if (!aberta) return;
        const aoTeclar = (e: KeyboardEvent) =>
            e.key === "Escape" && aoFecharRef.current();
        document.addEventListener("keydown", aoTeclar);
        const overflowAnterior = document.body.style.overflow;
        document.body.style.overflow = "hidden";
        painel.current?.focus();
        return () => {
            document.removeEventListener("keydown", aoTeclar);
            document.body.style.overflow = overflowAnterior;
        };
    }, [aberta]);

    if (!aberta) return null;

    return createPortal(
        <div className="fixed inset-0 z-50 flex items-end justify-center md:items-center">
            <div
                className="absolute inset-0 bg-black/45"
                onClick={aoFechar}
                aria-hidden
            />
            <div
                ref={painel}
                role="dialog"
                aria-modal="true"
                aria-label={titulo}
                tabIndex={-1}
                className={cn(
                    "relative flex max-h-[90dvh] w-full flex-col bg-superficie outline-none",
                    "rounded-t-3xl md:max-w-lg md:rounded-3xl",
                )}
            >
                <header className="flex items-center justify-between gap-3 border-b border-borda px-5 py-4">
                    <h2 className="text-lg font-bold">{titulo}</h2>
                    <button
                        type="button"
                        onClick={aoFechar}
                        aria-label="Fechar"
                        className="grid size-9 place-items-center rounded-full hover:bg-borda/40"
                    >
                        <X className="size-5" />
                    </button>
                </header>
                <div className="overflow-y-auto px-5 py-4">{children}</div>
                {rodape && (
                    <footer className="border-t border-borda px-5 py-4 pb-seguro">
                        {rodape}
                    </footer>
                )}
            </div>
        </div>,
        document.body,
    );
}