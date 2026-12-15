import { z } from "zod";
import { idSchema, nulo, textoNulo } from "./comum";

export const TIPOS_CATEGORIA = ["composicao", "venda"] as const;
export const GRUPOS = ["prato", "bebida"] as const;

export const categoriaSchema = z.object({
    id: idSchema,
    restaurante_id: idSchema,
    nome: z.string(),
    descricao: textoNulo,
    ordem_exibicao: z.number().int(),
    ativo: z.boolean(),
    tipo: z.enum(TIPOS_CATEGORIA),
    grupo: nulo(z.enum(GRUPOS)),
});

export const categoriaAtualizadaSchema = categoriaSchema.extend({
    itens_movidos: z.number().int().default(0),
});

export type Categoria = z.infer<typeof categoriaSchema>;
export type CategoriaAtualizada = z.infer<typeof categoriaAtualizadaSchema>;
export type TipoCategoria = (typeof TIPOS_CATEGORIA)[number];
export type Grupo = (typeof GRUPOS)[number];