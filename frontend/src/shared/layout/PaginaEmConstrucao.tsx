import { Construction } from "lucide-react";
import { EstadoVazio } from "@/shared/components";

export function PaginaEmConstrucao({ titulo }: { titulo: string }) {
    return (
        <EstadoVazio
            icone={<Construction className="size-6" />}
            titulo={titulo}
            descricao="Esta tela entra numa próxima onda."
        />
    );
}
