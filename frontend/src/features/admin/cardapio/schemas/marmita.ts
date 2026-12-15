import { z } from "zod";
import {
    decimal,
    decimalNulo,
    idSchema,
    inteiroNulo,
    textoNulo,
} from "./comum";

// Valores de MealBoxKind no backend (conferir no primeiro teste contra a API)
export const TIPOS_MARMITA = ["PRONTA", "PERSONALIZAVEL"] as const;
export const tipoMarmitaSchema = z.enum(TIPOS_MARMITA);

// ----------------------------- saída -----------------------------
export const marmitaResumoSchema = z.object({
    id: idSchema,
    nome: z.string(),
    tipo: tipoMarmitaSchema,
    tamanho: textoNulo,
    preco: decimal,
    ativo: z.boolean(),
    destaque: z.boolean(),
    imagem_url: textoNulo,
    serve_hoje: z.boolean(),
    esgotado_hoje: z.boolean(),
    pedidos_30d: inteiroNulo, // mini-fase de backend (C)
});

export const marmitaSchema = marmitaResumoSchema.extend({
    descricao: textoNulo,
    calorias_kcal: inteiroNulo,
    proteina_g: decimalNulo,
    carboidrato_g: decimalNulo,
    gordura_g: decimalNulo,
    categorias: z
        .array(
            z.object({
                categoria_alimento_id: idSchema,
                categoria_nome: z.string(),
                quantidade_exigida: z.number().int(),
                opcional: z.boolean().default(false), // mini-fase de backend (A)
            }),
        )
        .default([]),
    composicao: z
        .array(
            z.object({
                alimento_id: idSchema,
                alimento_nome: z.string(),
                quantidade_fixa: z.number().int(),
            }),
        )
        .default([]),
});

export const listaMarmitasSchema = z.object({
    itens: z.array(marmitaResumoSchema),
    total: z.number().int(),
});

// ----------------------------- entrada ---------------------------
export const marmitaEntradaSchema = z
    .object({
        nome: z.string().trim().min(2, "Informe o nome (mínimo 2 letras).").max(120),
        descricao: z.string().trim().max(500).nullable(),
        tipo: tipoMarmitaSchema,
        tamanho: z.string().trim().max(40).nullable(),
        preco: z.number().min(0, "O preço não pode ser negativo."),
        ativo: z.boolean(),
        destaque: z.boolean(),
        calorias_kcal: z.number().int().min(0).max(10000).nullable(),
        proteina_g: z.number().min(0).nullable(),
        carboidrato_g: z.number().min(0).nullable(),
        gordura_g: z.number().min(0).nullable(),
        categorias: z.array(
            z.object({
                categoria_alimento_id: idSchema,
                quantidade_exigida: z.number().int().min(0).max(50),
                opcional: z.boolean(),
            }),
        ),
        composicao: z.array(
            z.object({
                alimento_id: idSchema,
                quantidade_fixa: z.number().int().min(1).max(50),
            }),
        ),
    })
    .superRefine((m, ctx) => {
        const erro = (message: string, path: string) =>
            ctx.addIssue({ code: "custom", message, path: [path] });

        if (m.tipo === "PERSONALIZAVEL") {
            if (m.composicao.length > 0)
                erro("Marmita personalizável não tem composição fixa.", "composicao");
            if (m.categorias.length === 0)
                erro("Adicione ao menos uma categoria.", "categorias");
            const ids = m.categorias.map((c) => c.categoria_alimento_id);
            if (new Set(ids).size !== ids.length)
                erro("Categoria repetida na marmita.", "categorias");
            if (
                m.categorias.length > 0 &&
                m.categorias.every((c) => c.quantidade_exigida === 0)
            )
                erro("Ao menos uma categoria deve ter quantidade maior que zero.", "categorias");
        } else {
            if (m.categorias.length > 0)
                erro("Marmita pronta não usa categorias.", "categorias");
            if (m.composicao.length === 0)
                erro("Adicione ao menos um alimento à composição.", "composicao");
            const ids = m.composicao.map((c) => c.alimento_id);
            if (new Set(ids).size !== ids.length)
                erro("Alimento repetido na composição.", "composicao");
        }
    });

export type MarmitaResumo = z.infer<typeof marmitaResumoSchema>;
export type Marmita = z.infer<typeof marmitaSchema>;
export type MarmitaEntrada = z.infer<typeof marmitaEntradaSchema>;
export type TipoMarmita = (typeof TIPOS_MARMITA)[number];