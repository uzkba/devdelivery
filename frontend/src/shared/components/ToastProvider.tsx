import { useCallback, useRef, useState, type ReactNode } from "react";
import { ToastContexto } from "./toastContexto";

export function ToastProvider({ children }: { children: ReactNode }) {
    const [msg, setMsg] = useState<string | null>(null);
    const timer = useRef<number | undefined>(undefined);

    const mostrar = useCallback((m: string) => {
        setMsg(m);
        window.clearTimeout(timer.current);
        timer.current = window.setTimeout(() => setMsg(null), 2600);
    }, []);

    return (
        <ToastContexto.Provider value={mostrar}>
            {children}
            {msg && (
                <div
                    role="status"
                    className="fixed left-1/2 z-40 max-w-[calc(100%-2rem)] -translate-x-1/2 rounded-2xl bg-texto px-4.5 py-3 text-center text-sm font-bold text-fundo bottom-[calc(92px+env(safe-area-inset-bottom,0px))] lg:bottom-8"
                >
                    {msg}
                </div>
            )}
        </ToastContexto.Provider>
    );
}
