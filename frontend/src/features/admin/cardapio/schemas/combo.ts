import { z } from "zod";
import { decimal, idSchema, inteiroNulo, textoNulo } from "./comum";
import { tipoMarmitaSchema } from "./marmita";

// ----------------------------- saída -----------------------------
export const comboResumoSchema = z.object({
    id: idSchema,
    nome: z.string(),
    preco: decimal,
    ativo: z.boolean(),
    destaque: z.boolean(),
    imagem_url: textoNulo,
    possui_marmita_personalizavel: z.boolean(),
    possui_item_inativo: z.boolean(),
    serve_hoje: z.boolean(),
    esgotado_hoje: z.boolean(),
    pedidos_30d: inteiroNulo, // mini-fase de backend (C)
});

export const comboSchema = comboResumoSchema.extend({
    descricao: textoNulo,
    itens_marmita: z
        .array(
            z.object({
                marmita_id: idSchema,
                marmita_nome: z.string(),
                marmita_tipo: tipoMarmitaSchema,
                quantidade: z.number().int(),
            }),
        )
        .default([]),
    itens_alimento: z
        .array(
            z.object({
                alimento_id: idSchema,
                alimento_nome: z.string(),
                quantidade: z.number().int(),
            }),
        )
        .default([]),
});

export const listaCombosSchema = z.object({
    itens: z.array(comboResumoSchema),
    total: z.number().int(),
});

// ----------------------------- entrada ---------------------------
export const comboEntradaSchema = z
    .object({
        nome: z.string().trim().min(2, "Informe o nome (mínimo 2 letras).").max(120),
        descricao: z.string().trim().max(500).nullable(),
        preco: z.number().min(0, "O preço não pode ser negativo."),
        ativo: z.boolean(),
        destaque: z.boolean(),
        itens_marmita: z.array(
            z.object({
                marmita_id: idSchema,
                quantidade: z.number().int().min(1).max(20),
            }),
        ),
        itens_alimento: z.array(
            z.object({
                alimento_id: idSchema,
                quantidade: z.number().int().min(1).max(20),
            }),
        ),
    })
    .superRefine((c, ctx) => {
        const erro = (message: string, path: string) =>
            ctx.addIssue({ code: "custom", message, path: [path] });

        if (c.itens_marmita.length === 0 && c.itens_alimento.length === 0)
            erro("O combo precisa de ao menos um item.", "itens_marmita");
        const marmitas = c.itens_marmita.map((i) => i.marmita_id);
        if (new Set(marmitas).size !== marmitas.length)
            erro("Marmita repetida; aumente a quantidade do item existente.", "itens_marmita");
        const alimentos = c.itens_alimento.map((i) => i.alimento_id);
        if (new Set(alimentos).size !== alimentos.length)
            erro("Alimento repetido; aumente a quantidade do item existente.", "itens_alimento");
    });

export type ComboResumo = z.infer<typeof comboResumoSchema>;
export type Combo = z.infer<typeof comboSchema>;
export type ComboEntrada = z.infer<typeof comboEntradaSchema>;