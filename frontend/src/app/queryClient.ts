import { QueryClient } from "@tanstack/react-query";
import { ZodError } from "zod";
import { ErroApi } from "@/shared/api/http";

export const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            staleTime: 30_000,
            refetchOnWindowFocus: false,
            retry: (tentativas, erro) => {
                if (erro instanceof ZodError) return false;
                if (erro instanceof ErroApi && erro.status < 500) return false;
                return tentativas < 2;
            },
        },
    },
});