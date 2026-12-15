import { z } from "zod";
import {
    decimalNulo,
    idSchema,
    inteiroNulo,
    nulo,
    textoNulo,
} from "./comum";

export const UNIDADES_PORCAO = ["g", "kg", "ml", "l"] as const;

export const componenteSchema = z.object({
    nome: z.string(),
    descricao: textoNulo,
});

export const alimentoSchema = z.object({
    id: idSchema,
    nome: z.string(),
    descricao: textoNulo,
    categoria_id: nulo(idSchema),
    categoria_venda_id: nulo(idSchema),
    vendavel_avulso: z.boolean(),
    preco_avulso: decimalNulo,
    destaque: z.boolean(),
    imagem_url: textoNulo,
    ativo: z.boolean(),
    serve_pessoas: inteiroNulo,
    porcao_quantidade: decimalNulo,
    porcao_unidade: nulo(z.enum(UNIDADES_PORCAO)),
    tempo_preparo_minutos: inteiroNulo,
    calorias_kcal: inteiroNulo,
    proteina_g: decimalNulo,
    carboidrato_g: decimalNulo,
    gordura_g: decimalNulo,
    componentes: z.array(componenteSchema).default([]),
    serve_hoje: z.boolean(),
    esgotado_hoje: z.boolean(),
    // Campos combinados para a mini-fase de backend (A–C): enquanto não existirem,
    // vegetariano vira false e pedidos_30d vira null, e a tela esconde os dois.
    vegetariano: z.boolean().default(false),
    pedidos_30d: inteiroNulo,
});

export const listaAlimentosSchema = z.array(alimentoSchema);

export type Alimento = z.infer<typeof alimentoSchema>;
export type UnidadePorcao = (typeof UNIDADES_PORCAO)[number];