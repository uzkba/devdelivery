import { useSyncExternalStore } from "react";

export function useMediaQuery(consulta: string): boolean {
    return useSyncExternalStore(
        (aviso) => {
            const mq = window.matchMedia(consulta);
            mq.addEventListener("change", aviso);
            return () => mq.removeEventListener("change", aviso);
        },
        () => window.matchMedia(consulta).matches,
        () => false,
    );
}
