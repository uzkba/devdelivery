import { z } from "zod";

export const MODOS_DISPONIBILIDADE = ["TODOS_OS_DIAS", "PERSONALIZADO"] as const;

const diaSchema = z.number().int().min(0).max(6);

export const disponibilidadeSchema = z.object({
    modo: z.enum(MODOS_DISPONIBILIDADE),
    dias: z.array(diaSchema),
    excecoes: z.array(z.object({ data: z.iso.date(), disponivel: z.boolean() })),
    serve_hoje: z.boolean(),
    esgotado_hoje: z.boolean(),
});

export const regraEntradaSchema = z
    .object({
        modo: z.enum(MODOS_DISPONIBILIDADE),
        dias: z.array(diaSchema),
    })
    .superRefine((r, ctx) => {
        const erro = (message: string) =>
            ctx.addIssue({ code: "custom", message, path: ["dias"] });

        if (new Set(r.dias).size !== r.dias.length) erro("Dia da semana repetido.");
        if (r.modo === "PERSONALIZADO" && r.dias.length === 0)
            erro("Escolha ao menos um dia (para parar de vender, desative o item).");
        if (r.modo === "TODOS_OS_DIAS" && r.dias.length > 0)
            erro("Todos os dias não aceita dias escolhidos.");
    });

export type Disponibilidade = z.infer<typeof disponibilidadeSchema>;
export type RegraEntrada = z.infer<typeof regraEntradaSchema>;
export type ModoDisponibilidade = (typeof MODOS_DISPONIBILIDADE)[number];