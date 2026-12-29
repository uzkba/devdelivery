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

// ----------------------------- entrada ---------------------------
const nomeCategoria = z
    .string()
    .trim()
    .min(1, "Informe o nome da categoria.")
    .max(60, "Use no máximo 60 letras.");
const descricaoCategoria = z.string().trim().max(300, "Use no máximo 300 letras.");
const ordemCategoria = z
    .number({ error: "Informe um número." })
    .int("Use um número inteiro.")
    .min(0, "Use 0 ou mais.");

export const categoriaFormularioSchema = z.object({
    nome: nomeCategoria,
    descricao: descricaoCategoria,
    ordem_exibicao: ordemCategoria,
});

export const categoriaCriarSchema = categoriaFormularioSchema
    .extend({
        tipo: z.enum(TIPOS_CATEGORIA),
        grupo: z.enum(GRUPOS).nullable(),
    })
    .superRefine((c, ctx) => {
        if (c.tipo === "venda" && c.grupo === null)
            ctx.addIssue({ code: "custom", message: "Escolha Pratos ou Bebidas.", path: ["grupo"] });
        if (c.tipo === "composicao" && c.grupo !== null)
            ctx.addIssue({
                code: "custom",
                message: "Só categoria de venda tem seção.",
                path: ["grupo"],
            });
    });

export const categoriaAtualizarSchema = z.object({
    nome: nomeCategoria.optional(),
    descricao: descricaoCategoria.optional(),
    ordem_exibicao: ordemCategoria.optional(),
    ativo: z.boolean().optional(),
    grupo: z.enum(GRUPOS).optional(),
});

export type CategoriaCriar = z.infer<typeof categoriaCriarSchema>;
export type CategoriaAtualizar = z.infer<typeof categoriaAtualizarSchema>;