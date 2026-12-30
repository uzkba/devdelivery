import { z } from "zod";

export const nulo = <T extends z.ZodType>(esquema: T) =>
    esquema.nullish().transform((valor) => valor ?? null);

export const decimal = z.coerce.number();
export const decimalNulo = nulo(z.coerce.number());
export const inteiroNulo = nulo(z.number().int());
export const textoNulo = nulo(z.string());

export const idSchema = z.guid();