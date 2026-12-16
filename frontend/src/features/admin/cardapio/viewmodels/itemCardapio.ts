import type { Recurso } from "../services/recursos";
import type { Grupo } from "../schemas/categoria";

export type TipoItem = "marmita" | "combo" | "alimento";
export type TomEstado = "neutro" | "sucesso" | "alerta" | "erro";

export type EstadoItem = { tom: TomEstado; rotulo: string };

export type ItemCardapio = {
    chave: string;
    id: string;
    recurso: Recurso;
    tipo: TipoItem;
    nome: string;
    subtitulo: string;
    preco: number | null;
    imagemUrl: string | null;
    ativo: boolean;
    destaque: boolean;
    vendavel: boolean;
    grupo: Grupo | null;
    estado: EstadoItem;
    visivelHoje: boolean;
    esgotadoHoje: boolean;
    pedidos30d: number | null;
};