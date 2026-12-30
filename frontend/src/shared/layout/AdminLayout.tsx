import { Bell, Utensils } from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { IconeBotao, Interruptor } from "@/shared/components";
import { cn } from "@/shared/lib/cn";
import {
    ITEM_AJUSTES,
    ITENS_PRINCIPAIS,
    SUB_AJUSTES,
    usePapelAtual,
} from "./navegacaoAdmin";

const NOME_PROVISORIO = "Seu restaurante"; // vem de GET /admin/restaurante (F3/F6)

const classeItem = (ativo: boolean) =>
    cn(
        "relative flex min-h-[52px] flex-1 flex-col items-center gap-[3px] py-1.5 text-xs",
        "lg:min-h-[46px] lg:flex-none lg:flex-row lg:gap-3 lg:rounded-controle lg:px-3.5 lg:py-0 lg:text-[15px]",
        ativo
            ? "font-bold text-marca-forte lg:bg-marca-suave"
            : "font-medium text-texto-suave",
    );

export function AdminLayout() {
    const papel = usePapelAtual();
    const { pathname } = useLocation();
    const [recebendo, setRecebendo] = useState(true); // stub: liga ao backend na F6

    const principais = ITENS_PRINCIPAIS.filter((i) => i.papeis.includes(papel));
    const subs = SUB_AJUSTES.filter((s) => s.papeis.includes(papel));
    const emAjustes = pathname.startsWith("/admin/ajustes");
    const data = new Intl.DateTimeFormat("pt-BR", {
        weekday: "long",
        day: "numeric",
        month: "long",
    }).format(new Date());
    const IconeAjustes = ITEM_AJUSTES.icone;

    return (
        <>
            <nav
                aria-label="Navegação do administrador"
                className={cn(
                    "fixed inset-x-0 bottom-0 z-25 flex justify-center border-t border-borda bg-superficie px-3 pt-2 pb-[calc(8px+env(safe-area-inset-bottom,0px))]",
                    "lg:inset-y-0 lg:right-auto lg:w-58 lg:flex-col lg:justify-start lg:overflow-auto lg:border-r lg:border-t-0 lg:px-3.5 lg:py-6",
                )}
            >
                <div className="flex w-[min(520px,100%)] lg:w-full lg:flex-col lg:gap-1">
                    <div className="hidden px-3.5 pb-5 font-display text-xl font-extrabold lg:block">
                        NexusDelivery
                        <small className="block font-sans text-xs font-normal text-texto-suave">
                            Painel do restaurante
                        </small>
                    </div>

                    {principais.map(({ para, rotulo, icone: Icone, fim }) => (
                        <NavLink
                            key={para}
                            to={para}
                            end={fim}
                            className={({ isActive }) => classeItem(isActive)}
                        >
                            <Icone className="size-6 lg:size-5" />
                            {rotulo}
                        </NavLink>
                    ))}

                    {/* Mobile: um item "Ajustes" que abre o menu de seções */}
                    {subs.length > 0 && (
                        <NavLink
                            to={ITEM_AJUSTES.para}
                            className={() =>
                                cn(classeItem(emAjustes), "lg:hidden")
                            }
                        >
                            <IconeAjustes className="size-6" />
                            {ITEM_AJUSTES.rotulo}
                        </NavLink>
                    )}

                    {/* Desktop: grupo com as seções listadas direto */}
                    {subs.length > 0 && (
                        <>
                            <div className="hidden px-3.5 pb-1.5 pt-4.5 text-[11px] font-bold uppercase tracking-[0.08em] text-texto-suave lg:block">
                                Ajustes
                            </div>
                            {subs.map((s) => (
                                <NavLink
                                    key={s.para}
                                    to={s.para}
                                    className={({ isActive }) =>
                                        cn(
                                            classeItem(isActive),
                                            "hidden lg:flex",
                                        )
                                    }
                                >
                                    {s.rotulo}
                                </NavLink>
                            ))}
                        </>
                    )}
                </div>
            </nav>

            <main className="mx-auto max-w-130 pb-27.5 min-[700px]:max-w-225 lg:max-w-none lg:pb-12 lg:pl-68 lg:pr-10">
                <div className="lg:mx-auto lg:max-w-310">
                    <div className="contents lg:flex lg:items-center lg:gap-5 lg:pb-1 lg:pt-5">
                        <header className="sticky top-0 z-20 flex items-center gap-3 bg-fundo px-5 pb-2.5 pt-[calc(env(safe-area-inset-top,0px)+14px)] lg:static lg:flex-1 lg:p-0 lg:px-5">
                            <div
                                className="grid size-11 shrink-0 place-items-center rounded-controle bg-marca-suave text-marca-forte"
                                aria-hidden
                            >
                                <Utensils className="size-6" />
                            </div>
                            <div className="min-w-0 flex-1">
                                <small className="block text-xs first-letter:uppercase text-texto-suave">
                                    {data}
                                </small>
                                <b className="block truncate font-display text-lg font-extrabold">
                                    {NOME_PROVISORIO}
                                </b>
                            </div>
                            {/* badge de novos pedidos / alertas entra na F6 */}
                            <IconeBotao rotulo="Notificações">
                                <Bell className="size-5.5" />
                            </IconeBotao>
                        </header>

                        <div className="px-5 pt-1 lg:w-85 lg:shrink-0 lg:p-0">
                            <Interruptor
                                ligado={recebendo}
                                aoAlternar={() => setRecebendo((v) => !v)}
                                titulo={
                                    recebendo
                                        ? "Recebendo pedidos"
                                        : "Pedidos pausados"
                                }
                                descricao={
                                    recebendo
                                        ? "Toque para pausar."
                                        : "Toque para voltar a receber."
                                }
                            />
                        </div>
                    </div>

                    <div className="px-5">
                        <Outlet />
                    </div>
                </div>
            </main>
        </>
    );
}
