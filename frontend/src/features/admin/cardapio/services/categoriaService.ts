import { z } from "zod";
import { httpAdmin } from "@/shared/api/httpAdmin";
import { categoriaSchema, type Categoria } from "../schemas/categoria";

const listaSchema = z.array(categoriaSchema);

export async function listarCategorias(): Promise<Categoria[]> {
    return listaSchema.parse(await httpAdmin<unknown>("/categorias"));
}